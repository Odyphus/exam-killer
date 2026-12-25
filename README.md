[![Exam Killer · 一套高效的考试速通方案](docs/assets/cover.png)](https://odyphus.github.io/exam-killer/)

<p align="center">
  <a href="#安装">安装</a>　·　
  <a href="#编题库">编题库</a>　·　
  <a href="#刷题">刷题</a>　·　
  <a href="#为什么这样复习">学习原理</a>　·　
  <a href="#公开样例">试做样例</a>　·　
  <a href="https://github.com/Odyphus/exam-killer-courses">共享资源库</a>　·　
  <a href="#一起改进-exam-killer">参与反馈</a>
</p>

# 考试终结者

**Exam Killer 是一套高效的考试速通方案。** 先弄清考什么，再用做题找出卡点，把时间留给还没掌握的内容。

**[▶ 用 1 分钟看懂 Exam Killer](https://www.bilibili.com/video/BV16HSbzsE8v/)**　以运筹学为例，看怎么编题、在 Codex 里逐题讲解，再拍下勾题单安排二刷。<br>
下载演示视频　[横屏 MP4 · 1:02](https://github.com/Odyphus/exam-killer/releases/download/v1.3.0/Exam-Killer.mp4) · [竖屏 MP4 · 0:53](https://github.com/Odyphus/exam-killer/releases/download/v1.3.0/Exam-Killer-vertical.mp4)

一刷，合上答案先自己做，再让 AI 讲清难点。二刷，隔一段时间重做没把握的题。这样练结合了[主动回忆和间隔练习](#为什么这样复习)。

这个 Codex Skill 有两种用法，选你现在需要的那一种。

| 你手里有什么 | 从这里开始 |
|---|---|
| 课件、作业、往年卷，还不知道该练哪些题 | [编题库](#编题库) · 按本次考试范围选题，拿到四份复习材料 |
| 已经有题册，想尽快学会做题 | [刷题](#刷题) · 按章梳理，做一道讲一道，拍下勾题单安排二刷 |

这个 Skill 还在早期阶段。如果哪一步用得不顺手，欢迎通过 Issue [提改进建议](https://github.com/Odyphus/exam-killer/issues/new?template=suggestion.yml)或[反馈问题](https://github.com/Odyphus/exam-killer/issues/new?template=problem.yml)。

## 安装

把下面这句话发给 Codex，安装后新开一个对话。已经装好就直接说「帮我编题库」或「带我刷题」。

~~~text
请用 $skill-installer 安装 https://github.com/Odyphus/exam-killer/tree/main/skills/exam-killer 并检查运行环境。
~~~

<details>
<summary>手动安装、从旧版迁移和环境要求</summary>

[下载技能 ZIP](https://github.com/Odyphus/exam-killer/releases/latest/download/exam-killer.zip)，解压后将 `exam-killer` 整个文件夹放入 `$CODEX_HOME/skills/`。未设置 CODEX_HOME 时，通常在用户主目录的 `.codex/skills/`。新对话里输入 `$exam-killer` 检查。若尚未显示，重启 Codex 后再试。

旧版 `exam-bank` 用户可以让 Codex 检查本地改动、备份旧版，再迁移到 `exam-killer`。

出册需要 Python 3.11+ 和 Node.js 20+。可让 Codex 检查环境，优先使用已有依赖。已在 Windows 上测试。新课可用随包字体。详见[运行手册](skills/exam-killer/references/commands.md)。

</details>

## 编题库

> 帮我编题库。先看看手头的资料，缺什么告诉我。资料够了就按这次考试的范围直接做完。

### 材料怎么给

AI 会主动提醒你准备哪些资料。把手头有的拖进对话，或指定一个资料文件夹。**一份写清范围、带例题的讲义就能开始。**

- **考试范围**　老师划的重点、题型分值表、最后一节课的笔记。也可以直接说考哪几章。
- **课程内容**　课件、教材、课堂笔记。用来确定知识点顺序和老师的讲法。
- **出题方式**　平时作业、例题、样卷、往年真题或回忆版。
- **核对依据**　有参考答案、批改记录、老师讲评，也一起发。

AI 先按本次考试范围列出考点，核对课件里的颜色标记，再从历年卷、指定作业、教材和课件中选原题。缺少练习的考法会单独列出，经你同意才用改编题或自编题补充。入册前会重新求解，核对答案和解析。多门课可以一起做，每门课按自己的考情编排。

### 做完会拿到什么

| 文件 | 怎么用 |
|---|---|
| **习题册 PDF** | 每章分 A 基础、B 变式、C 综合，同层按考点排列。新编题册按阅读顺序从 001 连续编号。 |
| **答案册 PDF** | 做完快速核对结果和关键得分点。 |
| **勾题单 PDF** | 按章列出习题册题号，一刷时直接圈出要重做的题。 |
| **解析册 MD** | 给 AI 讲题用的 Markdown 文件，按题号记录对应考点、推导、出处和易错点。换对话时和习题册一起发，无需打印。 |

### A、B、C 各练什么

| 层次 | 练什么 | 用线性规划举例 |
|---|---|---|
| **A · 基础必做** | 说得清概念和公式的适用条件，会做标准步骤。 | [015 题](https://odyphus.github.io/exam-killer/practice.html?course=or&n=15)　给出一列数，判断哪一行出基。 |
| **B · 巩固变式** | 条件变了、问法变了，仍能判断该用哪种方法。 | [032 题](https://odyphus.github.io/exam-killer/practice.html?course=or&n=32)　检验数最大，这一步的收益也最大吗？ |
| **C · 综合提高** | 把多个考点连起来，写完整推导，处理特殊情况。 | [034 题](https://odyphus.github.io/exam-killer/practice.html?course=or&n=34)　独立完成两阶段法，写出换基过程。 |

时间够，一刷按书序都做。时间紧，先做 A，再从 B、C 补齐还没练到的考点和老师强调的题型。

**建议习题册打印两份。** 第一本用来一刷，第二本留给二刷，免得看到上次的笔迹。习题册、答案册用 A4 黑白双面，勾题单用单面。

## 刷题

> 按我发的题册带我刷题。从第一章开始，我先自己做，每做完一道你再讲。

已有题册就能开始。即使这门课没收录在[共享资源库](https://github.com/Odyphus/exam-killer-courses)，也可以用自己的资料复习。

### 1　先看懂这一章在讲什么

每章开始，AI 会告诉你这一章有几道题，再用思维导图串起主要考点。比如学单纯形法，先搞懂“往哪走”和“能走多远”，再看检验数、比值和换基。

**零基础**就直接说。AI 会优先推荐一门覆盖本章、课时较少的 B 站速通课，告诉你先看哪一部分。找不到合适的课程时，会给出搜索词，比如「大学物理 机械波 波动方程 零基础 例题」。看完对应章节就回来做题。

[打开章节思维导图 · 运筹学](https://odyphus.github.io/exam-killer/samples/or/mindmap.html#ch-2)　点「只看思路」先读懂这一章要解决的几个问题。点开「单纯形迭代」，看看为什么工时够做五件、原料只够三件时只能做三件，再按下面的题号练习。你也可以把自己的题册或本章讲义交给 Codex，直接说「帮我画这一章的思维导图」。生成的 HTML 能离线打开。只有讲义时，导图只梳理知识点。

### 2　自己做一道，AI 讲一道

沿用你手里的原题、配图和上次进度。讲题时，AI 会指出本题对应的考点和题干线索，再解释原理、选法和推导。讲完易错点，**最后才集中列答案**。卡住了随时追问，答疑后接回原来的位置。

刷到[运筹学样例第 015 题](https://odyphus.github.io/exam-killer/practice.html?course=or&n=15)时，可以这样追问。

> **你**　我知道选第四行，可第二行为什么不用算？
>
> **AI**　要出基的是最先降到零的那个变量。第二行原来等于 2，入基列的系数是 −1。让入基变量增加 1，它反而从 2 变成了 3。它越走越大，当然不会先碰到零。

**发一次 `1`，讲完眼前这道题或一个独立小问。** 有关联的步骤会连着讲完，末尾直接贴出下一道原题。你可以先自己做，也可以在纸上做题时提前发 `1`，减少等待。答案恰好是 1 时，说「我算的是 1」。听过、独立做对、靠提示完成和还没掌握会分开记录。

### 3　一刷圈题，拍照生成二刷清单

做错、不会、拿不准、蒙对或看提示才会的题，直接在勾题单上圈号。一刷结束，把每页拍全，保留科目和章名，发给 AI。

AI 会把重复的题号合并，统计每章 A、B、C 各有多少题，按题册顺序列出二刷清单。看不清的标记会单独请你确认。

> **示例**　线性规划这章圈了 3 道题。A 层 015，B 层 032，C 层 034。隔天翻开第二本，合上答案把这三题再做一遍。

## 为什么这样复习

这套方法参考了 Ali Abdaal 的《高效备考技巧大师课》。两轮练习分别用到了两条有研究支持的学习原理。

- **主动回忆**　先靠自己想出方法，再看解答。这样更容易发现哪一步只能看懂、还不能独立完成。[看视频讲解 · 第 1 集 06:41](https://www.bilibili.com/video/BV1fc7tzTE4t/?p=1&t=401) · [课堂测验研究综述](https://pubmed.ncbi.nlm.nih.gov/33683913/)
- **间隔练习**　刚订正时还记得答案。换一章或隔天再做，检验能否重新想起关键步骤。[看视频讲解 · 第 2 集 00:00](https://www.bilibili.com/video/BV1fc7tzTE4t/?p=2&t=0) · [分散练习研究综述](https://pubmed.ncbi.nlm.nih.gov/16719566/)

勾题单可以当一张精简的[复习日志 · 第 2 集 06:04](https://www.bilibili.com/video/BV1fc7tzTE4t/?p=2&t=364)。圈题时顺手写一句卡点，二刷时先试着回答那个问题。

## 一起改进 Exam Killer

### 共享资源库

[共享资源库](https://github.com/Odyphus/exam-killer-courses)刚起步，收录的课程还很少。哪门课帮你听懂了一个难点？欢迎[提 Issue 推荐课程](https://github.com/Odyphus/exam-killer-courses/issues/new?template=recommend.yml)，也可以[直接提交 PR](https://github.com/Odyphus/exam-killer-courses/blob/main/CONTRIBUTING.md)。写下科目、原课链接，再用一两句话说说适合谁、帮你解决了什么问题。新学科也欢迎。

### 优化建议和问题反馈

- [提建议](https://github.com/Odyphus/exam-killer/issues/new?template=suggestion.yml)　哪一步最费时间？你希望它怎么做？
- [报问题](https://github.com/Odyphus/exam-killer/issues/new?template=problem.yml)　说说操作步骤和实际结果。题目有误请带上科目和题号。
- [更正课程信息](https://github.com/Odyphus/exam-killer-courses/issues/new?template=fix.yml)　链接失效或课程内容有变化，直接告诉资源库。

## 公开样例

**[复变函数与积分变换 · 完整示例](https://odyphus.github.io/exam-killer/practice.html?course=cx)**　6 章，372 题。先试做一题，或 [下载完整题库和离线二刷工具](https://github.com/Odyphus/exam-killer/releases/latest/download/complex-analysis.zip)。打印习题册、答案册和勾题单，解析册交给 Codex 讲题。

另三门课各选几页，保留纸上原题号。试做页、答案、解析和导图都对应同一批题。点击课程名可直接练习。

| 课程 | 公开范围 | 题数 | 打印 | 讲题 |
| --- | --- | ---: | --- | --- |
| [复变函数与积分变换](https://odyphus.github.io/exam-killer/practice.html?course=cx) | 全册 | 372 | [习题](docs/samples/cx/exercises.pdf) · [答案](docs/samples/cx/answers.pdf) · [勾题单](docs/samples/cx/checklist.pdf) | [解析](docs/samples/cx/solutions.md) · [导图](https://odyphus.github.io/exam-killer/samples/cx/mindmap.html) |
| [运筹学](https://odyphus.github.io/exam-killer/practice.html?course=or) | 第 1–3、10、11 页 | 21 | [习题](docs/samples/or/exercises.pdf) · [答案](docs/samples/or/answers.pdf) | [解析](docs/samples/or/solutions.md) · [导图](https://odyphus.github.io/exam-killer/samples/or/mindmap.html) |
| [大学物理](https://odyphus.github.io/exam-killer/practice.html?course=ph) | 第 9、19、36、49 页 | 21 | [习题](docs/samples/ph/exercises.pdf) · [答案](docs/samples/ph/answers.pdf) | [解析](docs/samples/ph/solutions.md) · [导图](https://odyphus.github.io/exam-killer/samples/ph/mindmap.html) |
| [数据结构与算法](https://odyphus.github.io/exam-killer/practice.html?course=ds) | 第 5、13、22、32 页 | 20 | [习题](docs/samples/ds/exercises.pdf) · [答案](docs/samples/ds/answers.pdf) | [解析](docs/samples/ds/solutions.md) · [导图](https://odyphus.github.io/exam-killer/samples/ds/mindmap.html) |

[下载三科节选](https://github.com/Odyphus/exam-killer/releases/latest/download/sample-pages.zip)　·　[在浏览器打开复变二刷工具](https://odyphus.github.io/exam-killer/samples/cx/retry.html)

## 题目怎么检查

Codex 从无答案题面重新求解，记录关键推理，核对原答案和解析。程序检查考点覆盖、来源页码、题号、单选答案、纯数值误差、页边距、书写空间、目录、题答切片和打印包。推理是否成立仍要按学科判断。发现错题请在 [Issue](https://github.com/Odyphus/exam-killer/issues/new?template=problem.yml) 附科目、版本、题号与问题，隐去个人信息。

[题源格式](skills/exam-killer/references/schema.md) · [编题细则](skills/exam-killer/references/authoring.md) · [设计依据与测试方法](DEVELOPMENT.md) · [第三方组件与样例说明](NOTICE.md)

代码按 [MIT](LICENSE) 开源。样例题目、插图、课程内容和第三方组件单独说明。
