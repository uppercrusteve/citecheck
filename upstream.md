# 上游

## 来源

- repo: elementalsouls/Claude-BugHunter
  took: 「每条判断挂上游引用、让证据可审」的做法；本工具把引用从正文挪到 upstream.md 并改成可达性检查。未搬代码。
  license: MIT
  path: README.md

- repo: mocasus/unprompted
  took: 规则登记时写实现文件路径（`path:`）而不是仓库首页的做法。未搬代码。
  license: MIT
  path: skills/unprompted/scripts/slop-audit.mjs

## 许可

两条上游都是 MIT，允许搬代码；本轮全部重写，未搬运代码，故不附上游 LICENSE。

## 我们加了什么

上游：引用写在正文里，格式靠人守，没人核。
这里：把 `path:` 做成结构字段，用 `gh api` 核可达；宽松许可不给路径判错，非宽松给路径要求声明只抄思路。
出处从「写了没有」变成「点开能不能看见」。

## 没借什么

- 上游的漏洞分类与报告模板（与出处可达性无关）
- 上游的 skill 装载方式（这是单文件 CLI，不是 skill）
- 不做内容比对与许可核对，只做存在性
