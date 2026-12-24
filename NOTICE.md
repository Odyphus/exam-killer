# 代码、组件和样例

Odyphus 编写的程序、技能说明与网站代码适用根目录的 MIT 许可。

复变函数全册与三科节选的题目、图示、解答、课内资料节选与其衍生的 PDF、题源和网页数据作为复习样例单列，不纳入上述代码许可。样例按对应课程整理，具体出处与改编情况见各科解析。请勿将其作为其他课程的考试说明。涉及署名、来源或勘误可通过仓库 Issues 按科目与题号联系维护者。

共享资源库提供课程和教材的简短推荐、试做建议和公开原页链接。视频与教材未打包，原作者的内容不在项目许可范围内。目录及贡献说明见[共享仓库](https://github.com/Odyphus/exam-killer-courses)。

## 随包组件

- `skills/exam-killer/scripts/engine/vendor` 下的 KaTeX、marked、pdf-lib 保留各自的 LICENSE 文件。MathJax、mhchemparser 和 svgpath 的运行文件与许可保存在同目录的 `mathjax.zip` 内。
- 中文静态字体 Review 来源于 Noto Sans SC 和 Noto Serif SC，含用于新课程的通用字形与标题子集。见 `scripts/engine/design/OFL.txt` 和 `docs/assets/OFL.txt`。Windows 字体由系统提供，未附带原字体文件。
- Python 与 Node.js 环境由使用者提供，Python 依赖列在 `scripts/requirements.txt`。测试浏览器和 Playwright 仅用于验证。
- Moodle、Anki 和 R/exams 是设计参考，未引入这些项目的源代码或服务。具体参考内容见 DEVELOPMENT.md。
