---
title: "linux超级命令 清理"
date: "2025-09-25 10:04:42"
published_at: "2025-09-25T02:04:42.720014712Z"
slug: "linuxchao-ji-ming-ling-qing-li"
permalink: "/archives/linuxchao-ji-ming-ling-qing-li"
author: "Ethan Wilkins"
categories: ["编程基础"]
tags: ["Linux", "指令"]
excerpt: "linux超级命令 清理 可以用下面这条命令，一次性完成更新索引、修复依赖、删除无效依赖和清理缓存，安全且不会误删重要包： sudo apt update && sudo apt --fix-broken install -y && sudo apt autoremove -y && sudo ap"
cover: "/upload/th%3Fid=OHR.PerseidsOregon_ZH-CN9427980491_1920x1080.jpg"
cover_file: "attachments/upload/th_id=OHR.PerseidsOregon_ZH-CN9427980491_1920x1080.jpg"
halo_post: "491f6bc3-941c-420f-be36-60e5341aa8ae"
halo_head_snapshot: "f8ed13f0-bc8f-46cb-89a1-1dd445ed39f4"
halo_base_snapshot: "f8ed13f0-bc8f-46cb-89a1-1dd445ed39f4"
halo_raw_type: "markdown"
restored_by: "base"
in_current_site: false
---

# linux超级命令 清理

可以用下面这条命令，一次性完成更新索引、修复依赖、删除无效依赖和清理缓存，安全且不会误删重要包：

```bash
sudo apt update && sudo apt --fix-broken install -y && sudo apt autoremove -y && sudo apt autoclean
```

------

### 各部分作用：

1. `apt update`：更新软件包索引
2. `apt --fix-broken install -y`：修复残留或损坏的依赖
3. `apt autoremove -y`：删除不再需要的依赖包
4. `apt autoclean`：清理过期或无效的本地缓存

执行后系统会尽量保持依赖完整，同时删除无用文件，释放空间。
