# citecheck

`upstream.md` 最容易写成一段漂亮的自我说明：借了谁、什么许可、我们改了哪儿，全是形容词。
真正能核的只有一样——**指到上游的那个文件，点得开**。这个工具只查这件事。

## 做什么

读 `upstream.md` 的「## 来源」段，逐个来源块要 `repo` / `took` / `license`，然后拿 `gh api` 去核：

- `C101` 宽松许可（MIT/Apache/BSD/ISC 等）却没给 `path` —— 说能搬，指不出搬哪，等于没交代
- `C102` `path` 在仓库里不存在 —— 文件名是编的，或者上游已经改名
- `C103` 仓库不存在 —— 整个来源是编的
- `C104` 非宽松许可给了 `path` 却没写「只抄思路 / 重写」—— 提醒不拦
- `C105` 缺「## 来源」段、repo 写不成 owner/repo、字段没有归属、同一仓库重复登记

宽松许可必须给路径，非宽松可以不给（反正不搬），这是这个工具唯一的立场。
登记完路径还有个副作用：下一轮上游改名，工具会先叫。

## 怎么跑

需要 `gh` 已登录，只要标准库，Python 3.10+。

```bash
python -m citecheck check upstream.md          # 查一个文件，目录里自带一份可直接跑
python -m citecheck check ../slopgate          # 也接受目录，顺带查它的 upstream.md
python -m citecheck check upstream.md --json   # 机器可读
python -m unittest discover -s . -t .          # 25 例，全部走假 fetcher，不联网
```

退出码：`0` 通过 / `1` 有问题 / `2` 读不了。`C104` 只是警告，不影响退出码。

### 一块来源长什么样

```markdown
## 来源

- repo: owner/name
  took: 借了哪个具体做法
  license: MIT
  path: path/to/the/file/you/actually/read
```

## 上游

`elementalsouls/Claude-BugHunter`（MIT）：每条规则挂已披露报告引用，让证据可审。
`mocasus/unprompted`（MIT）：规则的 `path` 指到实现文件而非仓库首页。思路级借鉴，未搬代码。详见 `upstream.md`。

## 许可

MIT，全文见 `LICENSE`。上游均 MIT 思路级借鉴，目录内无上游代码副本，故不附上游 LICENSE。

## 原创

上游把「结论要挂原始出处」写进内容规范，靠人自觉；这里把它变成**机器可达性检查**：
路径要能在仓库里 `gh api` 到，宽松许可不给路径直接判错，非宽松许可给了路径则要求声明只抄思路。
出处从「写没写」推进到「点不点得开」。

## 已知边界

- 只认 `## 来源` 段与 `- key: value` 行，表格、缩进变体、链接式引用都会漏。
- 可达 ≠ 对得上：文件存在不代表里面真有被借鉴的那段代码，这层还得人看。
- 依赖 `gh` 登录态与网络；私有仓在无权限时会报 `C103`，与「不存在」同码。
- 只查路径存在性，不拉文件内容，也不比对许可与仓库实际 LICENSE。
- `C104` 只看整个文件里有没有「思路」/「重写」字样，一个来源声明过就会把同文件其他来源一起放过。
