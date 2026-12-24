# 维护、验收与复现

## 设计依据

| 参考 | 这个项目采用的做法 | 对应验证 |
|---|---|---|
| [Moodle 题库与题目版本](https://docs.moodle.org/501/en/Question_bank) | 区分待复核的题和可正式入册的题。题干、答案、图、解析或来源一变，旧记录就失效。已打印版本保留原文件 | 调换两门课的复核表，整批拒收。只修改一道题，只有相关记录需要重审 |
| [Anki 的导入、识别重复项与更新](https://docs.ankiweb.net/manual/importing/text-files) | 每科使用稳定题号，迁移还比对题面、题型、选项、图、答案和容差。只改提示、解析或版式时保留刷题标记。两门课有相同题号也不能串用 | 保留未改题的错题标记和笔记。题干或答案改变时从迁移结果分离，原进度文件不变 |
| [R/exams 的题型、数值误差与压力测试](https://www.r-exams.org/tutorials/static_num_schoice/) | 一份题源输出多个载体。题面明确允许近似时，可逐题给纯数值答案指定绝对容差。使用十进制比较，单选题比对字母，文字和公式由编题者核对 | 用固定种子覆盖 500 组十进制差值、500 组二刷区间，另测容差端点、单位混入和负容差 |

以上项目只用作设计参考。试题没有上传到这些服务。

## 公开版验收

公开样例只从随包文件读取。复变函数与积分变换有完整的六章，另外三科仅保留原书部分页面。题号会跳跃，显示、带刷和重印均按实际书序取题，不能用位置代替原题号。

在仓库根目录运行以下命令。安装 Python 和 Node 依赖的方法见 [工作流](.github/workflows/check.yml)。

~~~sh
python -B skills/exam-killer/scripts/run.py doctor
python -B skills/exam-killer/scripts/run.py test
python -B tests/test_workflow.py -v
python -B tests/test_study.py -v
python -B tests/test_mindmap.py -v
python -B tests/check_examples.py
node tests/site.cjs
node tests/mindmap.cjs
~~~

## 修改示例

题册、解析、导图、读题数据与讲题工具共享同一份题号范围。变更前先确定允许公开的内容，再同步更新 tests/check_examples.py、主页和安装包。不要把私人原卷、原始课件、全册缓存或个人的学习进度加入仓库。公开版的题目包只从验证过的目录生成。

导图使用 StudyOS 的米白纸色，在系统浅色和深色设置下保持一致。每次发布检查新课建册、节选断号、圈题重印和手机页面。课程推荐在 [共享资源库](https://github.com/Odyphus/exam-killer-courses) 维护。
