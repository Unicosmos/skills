---
name: rsync-cheatsheet
description: rsync 速查手册，提供常用拷贝/同步/备份命令模板，人和 Agent 均可直接使用。
---

# rsync 速查手册（小白无脑版）

> 复制命令 → 替换路径 → 直接运行，注释清晰，绝不多废话。

## 核心规则（必读 1 次，避免翻车）

| 写法 | 含义 | 例子 |
|------|------|------|
| `源/` | 拷贝内容（文件夹内所有文件） | `/A/ → /B` 结果：`/B/文件` |
| `源`  | 拷贝目录本身 | `/A → /B` 结果：`/B/A` |

---

## 常用场景命令模板

### 1. 本地硬盘之间拷贝（带总进度条）

```bash
rsync -avP --info=progress2 <源路径>/ <目标路径>/
```

示例：
```bash
rsync -avP --info=progress2 /home/data/ /backup/data/
```

---

### 2. 网络挂载盘（OSSFS/NFS/SMB）之间拷贝（避免卡顿）

```bash
rsync -avP --no-whole-file <源路径>/ <目标路径>/
```

示例：
```bash
rsync -avP --no-whole-file /mnt/oss/源/ /mnt/oss/目标/
```

---

### 3. 远程同步（通过 SSH 推送到远程）

```bash
rsync -avP -e ssh <本地路径>/ root@<IP>:<远程路径>/
```

示例：
```bash
rsync -avP -e ssh /home/project/ root@192.168.1.100:/backup/project/
```

---

### 4. 从远程拉取到本地

```bash
rsync -avP -e ssh root@<IP>:<远程路径>/ <本地路径>/
```

示例：
```bash
rsync -avP -e ssh root@192.168.1.100:/data/logs/ /local/logs/
```

---

### 5. 增量备份（断点续传，中断后重新执行相同命令即可）

```bash
rsync -avP --no-whole-file <源路径>/ <目标路径>/
```

（同场景2，常用）

---

### 6. 校验两个目录是否完全一致（只检查，不拷贝）

```bash
rsync -avnc --no-whole-file <源路径>/ <目标路径>/
```

结果说明：
- 无任何输出 = 完全一致
- 列出文件 = 这些文件有差异

---

### 7. 演习模式（只看会拷贝哪些文件，不实际执行）

```bash
rsync -avn --no-whole-file <源路径>/ <目标路径>/
```

（加 `-n` 即为 dry-run，安全查看）

---

### 8. 后台运行（不怕 SSH 断开）

```bash
nohup rsync -avP --no-whole-file <源路径>/ <目标路径>/ > sync.log 2>&1 &
```

查看实时进度（若日志写在本地硬盘）：
```bash
tail -f sync.log
```

---

## 常用参数速查

| 参数 | 作用 |
|------|------|
| `-a` | 归档模式（保留权限、时间等） |
| `-v` | 显示详细过程 |
| `-P` | 显示进度条 + 断点续传（`--progress --partial`） |
| `--info=progress2` | 显示总进度（百分比+速度+剩余时间） |
| `--no-whole-file` | 网络盘必加，避免全量读取 |
| `-e ssh` | 使用 SSH 传输（远程同步用） |
| `-n` | 演习（dry-run），不实际拷贝 |
| `-c` | 比对文件校验和（更严格验证完整性） |
| `--delete` | 删除目标中多余文件（镜像同步） |

---

## 危险操作警告

- `--delete`：会删除目标目录中的额外文件，使用前务必先用 `-n` 演习确认。
- **斜杠陷阱**：拿不准时先用 `rsync -avn` 看看输出，确认无误再运行。

---

## 使用建议

1. 复制命令模板，替换路径。
2. 检查末尾的斜杠是否符合预期。
3. 如果不确定，先带 `-n` 跑一遍演习。
4. 确认无误后去掉 `-n` 正式执行。
5. 大文件/大目录请用 `nohup` 后台运行。

---

**保存这份手册，以后遇到任何拷贝任务，直接翻出来复制粘贴即可。**