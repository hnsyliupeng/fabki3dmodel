# assets — 下载落盘目录（按分类）

运行 `bash scripts/download_fabkit.sh` 后，文件按以下结构落盘：

```
assets/<分类>/<资产id>/<id>_<尺寸>_usd.zip + <id>_<尺寸>.glb
assets/components/{standard,non-standard,machine-parts}/<id>/...
```

- 分类与资产清单见 `../catalog/machines.json`、`../catalog/components.json`
- 本次下载报告：`_download_report.json`
- 二进制默认不进 Git（见 `.gitignore`），通过 GitHub Release 分包分发
