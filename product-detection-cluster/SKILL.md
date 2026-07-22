---
name: product-detection-cluster
description: 商品货架检测 + 未识别商品聚类 + 结果浏览，一条龙工具。
---

# 商品检测流水线

批量检测货架图中的商品，分离已识别/未识别，对未识别商品进行特征聚类，然后启动浏览器查看结果。

## 两个脚本

| 脚本 | 作用 |
|------|------|
| `run_pipeline.py` | 主力：上传图片 → 调用检测API → 切图 → OSS缓存 → DBSCAN聚类 → 输出 `cluster_info.txt` |
| `view_clusters.py` | 辅助：读取 `cluster_info.txt` → 生成分页图片画廊 → 启动本地HTTP服务器 |

`cluster_info.txt` 是上下游的接口文件。

## 使用步骤

### 第1步：设置环境变量

敏感信息（OSS 密钥、API 地址、本地路径）通过环境变量传入，**不硬编码在代码中**。

```bash
export OSS_ACCESS_KEY_ID="your_access_key_id"
export OSS_ACCESS_KEY_SECRET="your_access_key_secret"
export DETECTION_API_URL="http://your-api:port/api/goods_shelves"
export INPUT_ROOT="/path/to/input/images"
export OUTPUT_ROOT="/path/to/output"

# 可选，有默认值
export OSS_ENDPOINT="https://oss-cn-hangzhou.aliyuncs.com"
export OSS_BUCKET_NAME="for-intime-robot"
```

也可以写入 `.env` 文件（已 `.gitignore` 忽略）后用 `source .env` 加载。

#### view_clusters.py 的额外环境变量

```bash
export UNRECOGNIZED_IMAGE_DIR="/path/to/output/default/unrecognized_temp"
```

### 第2步：运行检测 + 聚类

```bash
python run_pipeline.py
```

流程：
1. 上传图片到 OSS
2. 多线程调用检测 API，下载切图，分离已识别/未识别
3. 检查 OSS 缓存（支持断点续跑）
4. 对未识别商品提取特征 → DBSCAN 聚类 → 输出 `cluster_info.txt`

### 第3步：浏览聚类结果

```bash
export UNRECOGNIZED_IMAGE_DIR="/path/to/output/default/unrecognized_temp"
python view_clusters.py <cluster_info.txt路径> [端口号]
```

默认端口 8000，会自动打开浏览器。功能：
- 左侧簇列表，可按数量排序
- 每页 60 张图片，前后翻页
- 点击图片放大预览

## 关键参数速查

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `DISTANCE_THRESHOLD` | 0.6 | API 检测距离阈值 |
| `CLUSTER_ENABLED` | True | 是否执行聚类 |
| `CLUSTER_EPS_FIXED` | 0.5 | 固定聚类半径 |
| `CLUSTER_MIN_SAMPLES` | 3 | 最小簇样本数 |
| `MAX_WORKERS_DETECT` | 10 | 检测并发数 |

## 注意事项

- 图片目录请挂载到本地，OSS 密钥需要写入权限
- OSS 密钥等敏感信息通过环境变量传入，**不要硬编码密钥到代码中**
- 聚类结果存储在 `OUTPUT_ROOT/all_unrecognized_clusters_<时间戳>/`
- `cluster_info.txt` 包含噪声二次聚类结果（宽松 eps），会追加到同一文件
- 运行前先 `source .env` 或手动 `export` 所有必填环境变量
