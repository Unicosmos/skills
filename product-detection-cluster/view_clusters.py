#!/usr/bin/env python3
"""
一键启动聚类图片浏览器（分页加载，稳定不卡顿）
用法: python view_clusters.py <cluster_info.txt路径> [端口号]
"""

import os
import re
import sys
import json
import webbrowser
import threading
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler

# ====== 图片目录（从环境变量读取，必填） ======
IMAGE_DIR = os.environ.get("UNRECOGNIZED_IMAGE_DIR", "")
# =============================================


def parse_cluster_info(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    blocks = re.split(r'\n\s*\n', content.strip())
    clusters = []

    for block in blocks:
        lines = block.strip().splitlines()
        if not lines:
            continue

        cluster_name = None
        images = []

        for line in lines:
            line = line.strip()
            if line.startswith('簇名:'):
                cluster_name = line.split('簇名:')[1].strip()
            elif 'local_cache://' in line:
                match = re.search(r'(unknown_\d+\.jpg)', line)
                if match:
                    images.append(match.group(1))

        if cluster_name and images:
            clusters.append({
                'name': cluster_name,
                'count': len(images),
                'images': images
            })

    return clusters


def generate_index_html(clusters, output_path):
    data_json = json.dumps(clusters, ensure_ascii=False)

    html = """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>聚类浏览器（分页版）</title>
    <style>
        * { margin:0; padding:0; box-sizing:border-box; }
        body { font-family: 'Segoe UI', sans-serif; background: #0d1117; color: #e6edf3; display: flex; height: 100vh; overflow: hidden; }
        #sidebar { width: 250px; background: #161b22; border-right: 1px solid #30363d; overflow-y: auto; padding: 16px 0; flex-shrink: 0; }
        #sidebar h2 { padding: 0 20px 12px; font-size: 18px; border-bottom: 1px solid #30363d; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }
        #sidebar h2 button { background: #30363d; border: none; color: #8b949e; padding: 4px 10px; border-radius: 4px; cursor: pointer; font-size: 12px; }
        #sidebar h2 button:hover { background: #484f58; color: #f0f6fc; }
        .nav-item { padding: 8px 20px; cursor: pointer; border-left: 3px solid transparent; transition: 0.15s; }
        .nav-item:hover { background: #1f2937; color: #f0f6fc; }
        .nav-item.active { background: #1f2937; border-left-color: #58a6ff; color: #f0f6fc; }
        .nav-item .badge { float: right; background: #30363d; border-radius: 12px; padding: 0 8px; font-size: 11px; line-height: 20px; }
        .nav-item.active .badge { background: #58a6ff; color: #0d1117; }
        #main { flex: 1; display: flex; flex-direction: column; background: #0d1117; overflow: hidden; }
        #main-header { display: flex; justify-content: space-between; border-bottom: 1px solid #30363d; padding: 16px 20px 12px; flex-shrink: 0; }
        #image-grid-container { flex: 1; overflow-y: auto; padding: 20px; }
        #image-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px,1fr)); gap: 14px; }
        .image-item { background: #161b22; border-radius: 8px; border: 1px solid #30363d; overflow: hidden; display: flex; flex-direction: column; }
        .image-item img { width: 100%; height: 140px; object-fit: contain; background: #0d1117; cursor: pointer; }
        .image-item .filename { padding: 6px; font-size: 11px; color: #8b949e; text-align: center; border-top: 1px solid #30363d; word-break: break-all; }
        #pagination { display: flex; justify-content: center; align-items: center; gap: 12px; padding: 16px; border-top: 1px solid #30363d; flex-shrink: 0; background: #161b22; }
        #pagination button { background: #30363d; border: none; color: #e6edf3; padding: 6px 16px; border-radius: 6px; cursor: pointer; font-size: 14px; }
        #pagination button:hover:not(:disabled) { background: #58a6ff; color: #0d1117; }
        #pagination button:disabled { opacity: 0.4; cursor: default; }
        #pagination span { color: #8b949e; font-size: 14px; }
        .modal { display: none; position: fixed; inset:0; background: rgba(0,0,0,0.85); justify-content: center; align-items: center; cursor: pointer; z-index: 999; }
        .modal img { max-width: 90%; max-height: 90%; border-radius: 8px; }
        .modal .close { position: absolute; top: 20px; right: 30px; font-size: 36px; color: #fff; }
        ::-webkit-scrollbar { width: 8px; }
        ::-webkit-scrollbar-track { background: #161b22; }
        ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 4px; }
        .loading-placeholder { color: #8b949e; text-align: center; padding: 40px; font-size: 16px; }
    </style>
</head>
<body>
    <div id="sidebar">
        <h2>
            📂 簇列表
            <button id="sortBtn" onclick="toggleSort()">⬇️ 降序</button>
        </h2>
        <div id="nav-list"></div>
    </div>
    <div id="main">
        <div id="main-header">
            <h1 id="current-cluster">选择簇</h1>
            <span id="image-count"></span>
        </div>
        <div id="image-grid-container">
            <div id="image-grid"></div>
        </div>
        <div id="pagination">
            <button id="prevPage" onclick="changePage(-1)">◀ 上一页</button>
            <span id="pageInfo">第 1 / 1 页</span>
            <button id="nextPage" onclick="changePage(1)">下一页 ▶</button>
        </div>
    </div>
    <div id="modal" onclick="closeModal()"><span class="close">&times;</span><img id="modal-img" src=""></div>

    <script>
        const data = JSON.parse('{data_json}');
        const baseUrl = window.location.origin + '/';
        const PAGE_SIZE = 60; // 每页60张

        let currentClusterIdx = 0;
        let currentPage = 1;
        let totalPages = 1;
        let sortDesc = true;

        // 排序切换
        function toggleSort() {
            sortDesc = !sortDesc;
            document.getElementById('sortBtn').textContent = sortDesc ? '⬇️ 降序' : '⬆️ 升序';
            renderNav();
            highlightCurrent();
        }

        function highlightCurrent() {
            document.querySelectorAll('.nav-item').forEach((el, idx) => {
                el.classList.toggle('active', idx === currentClusterIdx);
            });
        }

        // 渲染导航
        function renderNav() {
            const nav = document.getElementById('nav-list');
            nav.innerHTML = '';
            let sorted = data.map((c, idx) => ({ ...c, origIdx: idx }));
            sorted.sort((a, b) => sortDesc ? b.count - a.count : a.count - b.count);
            sorted.forEach((c) => {
                let el = document.createElement('div');
                el.className = 'nav-item' + (c.origIdx === currentClusterIdx ? ' active' : '');
                el.innerHTML = c.name + ' <span class="badge">'+c.count+'</span>';
                el.onclick = () => {
                    document.querySelectorAll('.nav-item').forEach(e=>e.classList.remove('active'));
                    el.classList.add('active');
                    currentClusterIdx = c.origIdx;
                    currentPage = 1;
                    renderCluster();
                };
                nav.appendChild(el);
            });
        }

        // 切换分页
        function changePage(delta) {
            let newPage = currentPage + delta;
            if (newPage < 1 || newPage > totalPages) return;
            currentPage = newPage;
            renderCluster();
        }

        // 更新分页按钮状态
        function updatePagination() {
            document.getElementById('pageInfo').textContent = `第 ${currentPage} / ${totalPages} 页`;
            document.getElementById('prevPage').disabled = (currentPage === 1);
            document.getElementById('nextPage').disabled = (currentPage === totalPages);
        }

        // 核心：渲染当前簇的当前页
        function renderCluster() {
            const c = data[currentClusterIdx];
            if (!c) return;

            document.getElementById('current-cluster').textContent = c.name;
            document.getElementById('image-count').textContent = c.count + ' 张';

            totalPages = Math.ceil(c.images.length / PAGE_SIZE);
            if (currentPage > totalPages) currentPage = totalPages;
            if (currentPage < 1) currentPage = 1;

            const start = (currentPage - 1) * PAGE_SIZE;
            const end = Math.min(start + PAGE_SIZE, c.images.length);
            const pageImages = c.images.slice(start, end);

            const grid = document.getElementById('image-grid');
            grid.innerHTML = '';

            if (pageImages.length === 0) {
                grid.innerHTML = '<div class="loading-placeholder">该页无图片</div>';
            } else {
                const frag = document.createDocumentFragment();
                pageImages.forEach((filename) => {
                    let div = document.createElement('div');
                    div.className = 'image-item';
                    let img = document.createElement('img');
                    img.src = baseUrl + filename; // 直接加载，只有60张，并发可控
                    img.alt = filename;
                    img.loading = 'lazy';
                    img.onerror = function() { this.style.display = 'none'; };
                    img.onclick = (e) => { e.stopPropagation(); openModal(img.src); };
                    let label = document.createElement('div');
                    label.className = 'filename';
                    label.textContent = filename;
                    div.appendChild(img);
                    div.appendChild(label);
                    frag.appendChild(div);
                });
                grid.appendChild(frag);
            }

            updatePagination();
            // 滚动到顶部
            document.getElementById('image-grid-container').scrollTop = 0;
        }

        // 模态框
        function openModal(url) {
            document.getElementById('modal').style.display = 'flex';
            document.getElementById('modal-img').src = url;
        }
        function closeModal() {
            document.getElementById('modal').style.display = 'none';
        }
        document.addEventListener('keydown', (e) => { if(e.key==='Escape') closeModal(); });

        // 初始化
        renderNav();
        if(data.length > 0) {
            currentClusterIdx = 0;
            renderCluster();
        }
    </script>
</body>
</html>
    """
    final_html = html.replace('{data_json}', data_json)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(final_html)
    print(f"✅ 生成主页: {output_path}")


def start_server(port):
    os.chdir(IMAGE_DIR)
    httpd = HTTPServer(('127.0.0.1', port), SimpleHTTPRequestHandler)

    def open_browser():
        time.sleep(1)
        webbrowser.open(f'http://localhost:{port}/')

    threading.Thread(target=open_browser, daemon=True).start()

    print(f"\n🚀 服务启动: http://localhost:{port}/")
    print(f"📁 图片目录: {IMAGE_DIR}")
    print("按 Ctrl+C 停止\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 停止服务")


def main():
    if len(sys.argv) < 2:
        print("用法: python view_clusters.py <cluster_info.txt路径> [端口]")
        sys.exit(1)

    info_file = sys.argv[1]
    if not os.path.exists(info_file):
        print(f"❌ 文件不存在: {info_file}")
        sys.exit(1)

    port = int(sys.argv[2]) if len(sys.argv) >= 3 else 8000

    print("📖 解析 cluster_info.txt ...")
    clusters = parse_cluster_info(info_file)
    print(f"✅ 解析完成，共 {len(clusters)} 个簇")

    if not IMAGE_DIR:
        print("❌ 未设置图片目录，请先设置环境变量：")
        print("   export UNRECOGNIZED_IMAGE_DIR=\"/path/to/unrecognized_temp\"")
        print("   提示：该目录通常为 run_pipeline.py 中 OUTPUT_ROOT 下的 default/unrecognized_temp")
        sys.exit(1)
    if not os.path.isdir(IMAGE_DIR):
        print(f"❌ 图片目录不存在: {IMAGE_DIR}")
        sys.exit(1)

    index_path = os.path.join(IMAGE_DIR, "index.html")
    generate_index_html(clusters, index_path)

    start_server(port)


if __name__ == "__main__":
    main()