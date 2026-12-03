# MangaCompress 维护约定

- 每次代码、行为或文档改动：在 `CHANGELOG.md` 当前版本下追加条目，使用 `Changed / Added / Fixed / Removed` 分类；不删除旧记录。
- 较大更新（GUI/交互、功能、依赖、启动方式、目录结构、CLI 参数、配置格式）：同步更新 `README.md`。
- 版本号以 `mangacompress/__init__.py` 的 `__version__` 为准，并与 `CHANGELOG.md` 的版本标题一致；同一版本不重复开段落。
- 提交或发布前检查：版本号、CHANGELOG、README、requirements.txt 一致；至少跑一次 `compileall` 和一次 GUI/压缩冒烟测试。
- 用户可见的变化要写清楚“为什么”和“怎么用”，不要只写“优化”。
