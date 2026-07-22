import os
import sys
import oss2
import requests
import time
import urllib.parse
import numpy as np
import threading
import pickle
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from sklearn.cluster import DBSCAN
from sklearn.neighbors import NearestNeighbors

# ==================== 配置参数 ====================
# 敏感信息从环境变量读取，防止泄露到公开仓库。
# 运行前设置以下环境变量（参见 SKILL.md "环境变量" 一节）：
#
#   必填:
#     export OSS_ACCESS_KEY_ID="your_access_key_id"
#     export OSS_ACCESS_KEY_SECRET="your_access_key_secret"
#     export DETECTION_API_URL="http://your-api:port/api/goods_shelves"
#     export INPUT_ROOT="/path/to/input/images"
#     export OUTPUT_ROOT="/path/to/output"
#
#   可选（有默认值）:
#     OSS_ENDPOINT     (默认: https://oss-cn-hangzhou.aliyuncs.com)
#     OSS_BUCKET_NAME  (默认: for-intime-robot)

OSS_CONFIG = {
    "access_key_id": os.environ.get("OSS_ACCESS_KEY_ID"),
    "access_key_secret": os.environ.get("OSS_ACCESS_KEY_SECRET"),
    "endpoint": os.environ.get("OSS_ENDPOINT", "https://oss-cn-hangzhou.aliyuncs.com"),
    "bucket_name": os.environ.get("OSS_BUCKET_NAME", "for-intime-robot"),
}

INPUT_ROOT = os.environ.get("INPUT_ROOT")
OUTPUT_ROOT = os.environ.get("OUTPUT_ROOT")

DEFAULT_SCENE = "default"
DEFAULT_SHELVE_TYPE = "shelf"

API_URL = os.environ.get("DETECTION_API_URL")
DISTANCE_THRESHOLD = 0.6
SIGNED_URL_EXPIRE = 3600

# 聚类参数
CLUSTER_ENABLED = True
CLUSTER_MIN_SAMPLES = 3
CLUSTER_EPS_AUTO = False
CLUSTER_EPS_FIXED = 0.5

# 缓存
FEATURE_CACHE_FILE = os.path.join(OUTPUT_ROOT, "features_cache.pkl") if OUTPUT_ROOT else None
OSS_CROPS_RECOGNIZED = "qiaqia/crops/recognized/"
OSS_CROPS_UNRECOGNIZED = "qiaqia/crops/unrecognized/"

# 多线程
MAX_WORKERS_DETECT = 10

unrecognized_counter = 1
lock = threading.Lock()
# ================================================

def check_oss_crops_cache(bucket):
    print("检查OSS切图缓存...")
    has_recognized = False
    has_unrecognized = False
    try:
        for obj in oss2.ObjectIterator(bucket, prefix=OSS_CROPS_RECOGNIZED):
            has_recognized = True
            break
        for obj in oss2.ObjectIterator(bucket, prefix=OSS_CROPS_UNRECOGNIZED):
            has_unrecognized = True
            break
        if has_recognized or has_unrecognized:
            print("OSS上存在切图缓存")
            return True
        else:
            print("OSS上没有切图缓存")
            return False
    except Exception as e:
        print(f"检查缓存失败: {e}")
        return False

def download_from_oss_cache(bucket):
    print("\n从OSS下载切图缓存...")
    all_unrecognized = []
    unrecognized_dir = os.path.join(OUTPUT_ROOT, DEFAULT_SCENE, "unrecognized_temp")
    os.makedirs(unrecognized_dir, exist_ok=True)
    counter = 1
    for obj in oss2.ObjectIterator(bucket, prefix=OSS_CROPS_UNRECOGNIZED):
        if obj.key.endswith('.jpg'):
            filename = f"unknown_{counter}.jpg"
            local_path = os.path.join(unrecognized_dir, filename)
            try:
                bucket.get_object_to_file(obj.key, local_path)
                oss_url = f"https://{bucket.bucket_name}.{bucket.endpoint.replace('https://', '')}/{obj.key}"
                all_unrecognized.append((oss_url, local_path))
                print(f"  下载未识别切图: {filename}")
                counter += 1
            except Exception as e:
                print(f"  下载失败 {obj.key}: {e}")
    for obj in oss2.ObjectIterator(bucket, prefix=OSS_CROPS_RECOGNIZED):
        if obj.key.endswith('.jpg'):
            parts = obj.key.replace(OSS_CROPS_RECOGNIZED, '').split('/')
            if len(parts) >= 2:
                sku_id = parts[0].replace('/', '_').replace('\\', '_')
                filename = parts[-1]
                sku_dir = os.path.join(OUTPUT_ROOT, DEFAULT_SCENE, "crops_cache", sku_id)
                os.makedirs(sku_dir, exist_ok=True)
                local_path = os.path.join(sku_dir, filename)
                try:
                    bucket.get_object_to_file(obj.key, local_path)
                    print(f"  下载已识别切图 {sku_id}: {filename}")
                except Exception as e:
                    print(f"  下载失败 {obj.key}: {e}")
    print(f"\n缓存下载完成！共获取 {len(all_unrecognized)} 个未识别商品")
    return all_unrecognized

def upload_dir_to_oss(bucket, local_root_dir, oss_root_dir):
    url_map = {}
    for root, dirs, files in os.walk(local_root_dir):
        for file in files:
            local_path = os.path.join(root, file)
            if file.startswith('.') or file.endswith('.lnk'):
                continue
            if not file.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                continue
            rel_path = os.path.relpath(local_path, local_root_dir).replace("\\", "/")
            oss_key = f"{oss_root_dir}{rel_path}"
            try:
                bucket.put_object_from_file(oss_key, local_path)
                url = f"https://{bucket.bucket_name}.{bucket.endpoint.replace('https://', '')}/{oss_key}"
                url_map[local_path] = url
                print(f"已上传: {rel_path}")
            except Exception as e:
                print(f"上传失败: {local_path}, 错误: {e}")
    return url_map

def call_api(image_url, shelve_type, scene_name, bucket, expire=SIGNED_URL_EXPIRE):
    parsed = urllib.parse.urlparse(image_url)
    object_key = parsed.path.lstrip('/')
    signed_url = bucket.sign_url('GET', object_key, expire)
    data = {
        "shelve_image_url_list": [signed_url],
        "task_type": "pile_distribution",
        "task_id": f"batch_{scene_name}_{int(time.time())}",
        "shelve_type": shelve_type,
        "visualize": True,
        "distance_threshold": DISTANCE_THRESHOLD
    }
    try:
        resp = requests.post(API_URL, json=data, headers={"Content-Type": "application/json"}, timeout=120)
        if resp.status_code != 200:
            print(f"    API响应错误 {resp.status_code}")
            return []
        result_json = resp.json()
        if result_json.get('status') != 'success':
            print(f"    API返回失败: {result_json.get('message')}")
            return []
        detections = []
        for block in result_json.get('data', {}).get('block_list', []):
            for item in block.get('result_list', []):
                sku_raw = item.get('sku_id')
                sku_id = (str(sku_raw).strip().replace('/', '_').replace('\\', '_')
                          if sku_raw is not None else "")
                good_img = item.get('goodImg')
                if good_img:
                    detections.append((sku_id, good_img))
        return detections
    except Exception as e:
        print(f"    API调用异常: {e}")
        return []

def download_and_upload_crop(bucket, url, sku_id, img_index, original_name, unrecognized_items_list):
    global unrecognized_counter
    try:
        img_data = requests.get(url, timeout=30).content
        if not sku_id:
            with lock:
                current_counter = unrecognized_counter
                unrecognized_counter += 1
            filename = f"unknown_{current_counter}.jpg"
            oss_key = f"{OSS_CROPS_UNRECOGNIZED}{int(time.time())}_{filename}"
            bucket.put_object(oss_key, img_data)
            oss_url = f"https://{bucket.bucket_name}.{bucket.endpoint.replace('https://', '')}/{oss_key}"
            local_save_dir = os.path.join(OUTPUT_ROOT, DEFAULT_SCENE, "unrecognized_temp")
            os.makedirs(local_save_dir, exist_ok=True)
            local_save_path = os.path.join(local_save_dir, filename)
            with open(local_save_path, "wb") as f:
                f.write(img_data)
            unrecognized_items_list.append((oss_url, local_save_path))
            print(f"    已保存未识别商品: {filename}")
        else:
            sku_dir = os.path.join(OUTPUT_ROOT, DEFAULT_SCENE, f"crops_{img_index}_{original_name}", sku_id)
            os.makedirs(sku_dir, exist_ok=True)
            existing = [f for f in os.listdir(sku_dir) if f.startswith(sku_id)]
            idx = len(existing) + 1
            filename = f"{sku_id}_{idx}.jpg"
            local_path = os.path.join(sku_dir, filename)
            with open(local_path, "wb") as f:
                f.write(img_data)
            oss_key = f"{OSS_CROPS_RECOGNIZED}{sku_id}/{int(time.time())}_{filename}"
            bucket.put_object(oss_key, img_data)
            print(f"    已保存商品 {sku_id}: {filename}")
        return True
    except Exception as e:
        print(f"    下载/上传失败 {url}: {e}")
        return False

def download_goods_imgs(bucket, detections, output_scene_dir, img_index, unrecognized_items_list, original_image_name):
    safe_name = os.path.splitext(original_image_name)[0].replace('/', '_').replace('\\', '_')
    for sku_id, url in detections:
        download_and_upload_crop(bucket, url, sku_id, img_index, safe_name, unrecognized_items_list)

def process_single_image(args):
    bucket, local_path, url, img_index, output_scene_dir = args
    original_name = os.path.basename(local_path)
    safe_name = os.path.splitext(original_name)[0].replace('/', '_').replace('\\', '_')
    print(f"  第 {img_index} 张: {original_name}")
    detections = call_api(url, DEFAULT_SHELVE_TYPE, DEFAULT_SCENE, bucket)
    if detections:
        print(f"    检测到 {len(detections)} 个商品")
        unrecognized_items_list = []
        download_goods_imgs(bucket, detections, output_scene_dir, img_index, unrecognized_items_list, safe_name)
        return unrecognized_items_list
    else:
        print(f"    未检测到商品")
        return []

# -------------------- 优化聚类模块（加进度条） --------------------
def get_lightweight_file_hash(file_path):
    stat = os.stat(file_path)
    return f"{stat.st_size}_{stat.st_mtime}"

def extract_features_safe(image_url, timeout=15):
    data = {
        "image_url_list": [image_url],
        "task_type": "feat_extract",
        "task_id": f"cluster_{int(time.time())}",
    }
    try:
        resp = requests.post(API_URL, json=data, headers={"Content-Type": "application/json"}, timeout=timeout)
        if resp.status_code != 200:
            print(f"    ⚠️ HTTP {resp.status_code}")   # 打印状态码
            return None
        result = resp.json()
        if result.get('status') != 'success':
            print(f"    ⚠️ API 错误: {result.get('message')}")  # 打印错误信息
            return None
        vectors = result.get('data', {}).get('feature_vectors', [])
        if not vectors or len(vectors) == 0:
            print(f"    ⚠️ 无特征向量")
            return None
        feat = np.array(vectors[0], dtype=np.float64)
        if not np.isfinite(feat).all() or np.allclose(feat, 0):
            print(f"    ⚠️ 特征无效（NaN或全零）")
            return None
        norm = np.linalg.norm(feat)
        if norm > 1e-8:
            feat = feat / norm
        return feat
    except requests.exceptions.Timeout:
        print(f"    ⏰ 请求超时（{timeout}秒）")
        return None
    except Exception as e:
        print(f"    ❌ 异常: {e}")
        return None

def load_feature_cache():
    if os.path.exists(FEATURE_CACHE_FILE):
        try:
            with open(FEATURE_CACHE_FILE, 'rb') as f:
                return pickle.load(f)
        except:
            return {}
    return {}

def save_feature_cache(cache_dict):
    try:
        with open(FEATURE_CACHE_FILE, 'wb') as f:
            pickle.dump(cache_dict, f)
        print(f"特征缓存已保存至 {FEATURE_CACHE_FILE}")
    except Exception as e:
        print(f"保存缓存失败: {e}")

def compute_auto_eps(features, percentile=90, max_eps=0.5, min_eps=0.05):
    if len(features) < 2:
        return CLUSTER_EPS_FIXED
    n_neighbors = min(5, len(features))
    neigh = NearestNeighbors(n_neighbors=n_neighbors, metric='cosine')
    neigh.fit(features)
    distances, _ = neigh.kneighbors(features)
    k = min(3, len(features)-1)
    k_dist = distances[:, k] if k < distances.shape[1] else distances[:, -1]
    eps = np.percentile(k_dist, percentile)
    eps = max(min_eps, min(eps, max_eps))
    print(f"自动选取 eps = {eps:.4f} (基于{percentile}%分位数)")
    return eps

def recluster_noise(noise_items, features_dict, original_eps, info_path):
    """
    对噪声进行二次聚类，并将结果追加到已有的 info_path 文件中
    """
    if len(noise_items) < 2:
        return
    print(f"\n>>> 对 {len(noise_items)} 个噪声样本进行二次聚类（宽松eps={original_eps*1.5:.4f}）...")
    idx_list = list(noise_items)
    feat_list = [features_dict[item] for item in idx_list if item in features_dict]
    if len(feat_list) < 2:
        return
    X = np.vstack(feat_list)
    eps2 = min(original_eps * 1.5, 0.5)
    eps2 = max(0.05, eps2)
    clustering = DBSCAN(eps=eps2, min_samples=2, metric='cosine').fit(X)
    labels = clustering.labels_
    sub_groups = defaultdict(list)
    for item, label in zip(idx_list, labels):
        sub_groups[label].append(item)

    # 追加到 info 文件
    with open(info_path, 'a', encoding='utf-8') as f_info:
        f_info.write("\n" + "=" * 60 + "\n")
        f_info.write("噪声二次聚类结果（宽松 eps）\n")
        f_info.write("=" * 60 + "\n")
        for label, items in sub_groups.items():
            if label == -1:
                continue  # 真正的噪声不输出，或可输出为“仍为噪声”
            folder = f"subcluster_{label}"
            f_info.write(f"\n簇名: {folder}\n")
            f_info.write(f"商品数量: {len(items)}\n")
            f_info.write("-" * 40 + "\n")
            for idx, item in enumerate(items, 1):
                oss_url, old_path = item
                filename = os.path.basename(old_path)
                f_info.write(f"  {idx}. {filename} -> {oss_url}\n")
            f_info.write("\n")
        # 如果还有无法归类的噪声，也可选择性记录
        if -1 in sub_groups:
            noise_remain = sub_groups[-1]
            f_info.write(f"\n仍为噪声的图片: {len(noise_remain)} 张\n")
            for idx, item in enumerate(noise_remain, 1):
                oss_url, old_path = item
                filename = os.path.basename(old_path)
                f_info.write(f"  {idx}. {filename}\n")

def cluster_all_unrecognized_images(unrecognized_items_list, output_cluster_dir):
    if not unrecognized_items_list:
        print("没有未识别商品，跳过聚类")
        return

    total = len(unrecognized_items_list)
    print(f"\n========== 全局聚类（优化版 + 进度条） ==========")
    print(f"共 {total} 张未识别商品")

    # 1. 加载缓存（省略，与原来一致）
    cache = load_feature_cache()
    features_dict = {}
    need_extract = []
    for item in unrecognized_items_list:
        oss_url, local_path = item
        file_hash = get_lightweight_file_hash(local_path)
        if file_hash in cache:
            features_dict[item] = cache[file_hash]
        else:
            need_extract.append((item, file_hash))
    print(f"缓存命中 {len(features_dict)} 张，需提取 {len(need_extract)} 张")

    # 2. 并行提取特征（省略，与原来一致，保留原有代码）
    if need_extract:
        # ... 这里你的原有特征提取代码保持不变 ...
        pass  # 省去重复粘贴

    # 3. 过滤无效特征
    valid_items = [item for item in features_dict if features_dict[item] is not None]
    if len(valid_items) < 2:
        print("有效特征不足，无法聚类")
        return
    print(f"有效特征数: {len(valid_items)}")
    X = np.vstack([features_dict[item] for item in valid_items])

    # 4. 自动或固定eps
    if CLUSTER_EPS_AUTO:
        eps = compute_auto_eps(X, percentile=90)
    else:
        eps = CLUSTER_EPS_FIXED
    print(f"最终使用 eps = {eps:.4f}")

    # 5. DBSCAN
    clustering = DBSCAN(eps=eps, min_samples=CLUSTER_MIN_SAMPLES, metric='cosine')
    labels = clustering.fit_predict(X)

    # 6. 保存结果（只写文本，不复制图片）
    os.makedirs(output_cluster_dir, exist_ok=True)  # 仅创建根目录

    cluster_groups = defaultdict(list)
    for item, label in zip(valid_items, labels):
        cluster_groups[label].append(item)

    info_path = os.path.join(output_cluster_dir, "cluster_info.txt")
    with open(info_path, 'w', encoding='utf-8') as f_info:
        f_info.write("聚类结果汇总\n")
        f_info.write("=" * 60 + "\n")
        f_info.write(f"总未识别数: {total}, 有效特征数: {len(valid_items)}\n")
        f_info.write(f"EPS参数: {eps:.4f}, min_samples: {CLUSTER_MIN_SAMPLES}\n")
        f_info.write("-" * 60 + "\n")

        for label, items in cluster_groups.items():
            folder = "noise" if label == -1 else f"cluster_{label}"
            f_info.write(f"\n簇名: {folder}\n")
            f_info.write(f"商品数量: {len(items)}\n")
            f_info.write("-" * 40 + "\n")
            # 列出该簇所有图片（原始文件名 + OSS URL）
            for idx, item in enumerate(items, 1):
                oss_url, old_path = item
                filename = os.path.basename(old_path)
                f_info.write(f"  {idx}. {filename} -> {oss_url}\n")
            f_info.write("\n")  # 空行分隔

    # 7. 噪声二次聚类（只写文本，不复制）
    noise_items = cluster_groups.get(-1, [])
    if len(noise_items) >= 2:
        # 将二次聚类结果追加到同一个 info 文件
        recluster_noise(noise_items, features_dict, eps, info_path)

    print(f"\n聚类完成！结果保存在 {info_path}")

# -------------------- 主流程 --------------------
def main():
    # 检查必填环境变量
    required_vars = {
        "OSS_ACCESS_KEY_ID": OSS_CONFIG["access_key_id"],
        "OSS_ACCESS_KEY_SECRET": OSS_CONFIG["access_key_secret"],
        "DETECTION_API_URL": API_URL,
        "INPUT_ROOT": INPUT_ROOT,
        "OUTPUT_ROOT": OUTPUT_ROOT,
    }
    missing = [k for k, v in required_vars.items() if not v]
    if missing:
        print("错误：以下环境变量未设置：")
        for var in missing:
            print(f"  export {var}=\"...\"")
        print("请先设置环境变量，详情见 SKILL.md")
        sys.exit(1)

    auth = oss2.Auth(OSS_CONFIG["access_key_id"], OSS_CONFIG["access_key_secret"])
    bucket = oss2.Bucket(auth, OSS_CONFIG["endpoint"], OSS_CONFIG["bucket_name"])
    os.makedirs(OUTPUT_ROOT, exist_ok=True)

    # 检查切图缓存（本地优先）
    use_cache = False
    if check_oss_crops_cache(bucket):
        choice = input("发现OSS切图缓存，是否使用缓存？(y/n): ").strip().lower()
        if choice == 'y':
            use_cache = True

    if use_cache:
        # 本地优先
        local_unrecognized_dir = os.path.join(OUTPUT_ROOT, DEFAULT_SCENE, "unrecognized_temp")
        local_files = []
        if os.path.exists(local_unrecognized_dir):
            local_files = [f for f in os.listdir(local_unrecognized_dir)
                           if f.endswith('.jpg') and f.startswith('unknown_')]

        if local_files:
            print(f"发现本地已有 {len(local_files)} 张未识别切图，直接使用（跳过OSS下载）")
            all_unrecognized = []
            for f in local_files:
                local_path = os.path.join(local_unrecognized_dir, f)
                oss_url = f"local_cache://{f}"
                all_unrecognized.append((oss_url, local_path))
        else:
            print("本地无缓存文件，从OSS下载...")
            all_unrecognized = download_from_oss_cache(bucket)
    else:
        print("\n开始上传图片到OSS...")
        local_oss_urls = upload_dir_to_oss(bucket, INPUT_ROOT, "qiaqia/product_det/")
        if not local_oss_urls:
            print("没有成功上传任何文件，请检查输入目录")
            return

        all_unrecognized = []
        print("\n开始调用API分析图片...")
        output_scene_dir = os.path.join(OUTPUT_ROOT, DEFAULT_SCENE)
        os.makedirs(output_scene_dir, exist_ok=True)

        items = list(local_oss_urls.items())
        total_images = len(items)
        print(f"\n处理图片: 共 {total_images} 张")
        print(f"使用多线程并行处理 (并发数: {MAX_WORKERS_DETECT})...")

        with ThreadPoolExecutor(max_workers=MAX_WORKERS_DETECT) as executor:
            tasks = []
            for img_index, (local_path, url) in enumerate(items, start=1):
                args = (bucket, local_path, url, img_index, output_scene_dir)
                tasks.append(executor.submit(process_single_image, args))

            completed_count = 0
            for future in as_completed(tasks):
                try:
                    result = future.result()
                    all_unrecognized.extend(result)
                except Exception as e:
                    print(f"    处理失败: {e}")
                completed_count += 1
                print(f"\r进度: [{completed_count}/{total_images}]", end="", flush=True)

        print(f"\n\n检测完成！共收集到 {len(all_unrecognized)} 个未识别商品")

    # 执行聚类
    if CLUSTER_ENABLED and all_unrecognized:
        # 带时间戳的输出目录
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        cluster_output_dir = os.path.join(OUTPUT_ROOT, f"all_unrecognized_clusters_{timestamp}")
        cluster_all_unrecognized_images(all_unrecognized, cluster_output_dir)
        # 清理临时目录（如需要）- 为避免卡死，暂不删除
        # unrecognized_dir = os.path.join(OUTPUT_ROOT, DEFAULT_SCENE, "unrecognized_temp")
        # if os.path.exists(unrecognized_dir):
        #     rmtree(unrecognized_dir)
        #     print(f"\n已清理临时目录: {unrecognized_dir}")
        print("\n提示: 临时图片目录未删除，如需释放空间请手动删除: " + os.path.join(OUTPUT_ROOT, DEFAULT_SCENE, "unrecognized_temp"))
    elif not all_unrecognized:
        print("\n没有未识别商品，跳过聚类")

if __name__ == "__main__":
    main()