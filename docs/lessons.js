const lessons = [
  {
    "course": "运筹学",
    "use": "先看",
    "blocker": "第一次建模，分不清目标和限制。",
    "title": "线性规划和图解法",
    "url": "https://www.bilibili.com/video/BV1Uw411f7WM/?p=2",
    "author": "王树尧SJTU · P2",
    "time": "26:04",
    "practice": "自己画可行域，指出目标线往哪边移。",
    "code": "or",
    "n": 4,
    "topic": "图解法",
    "chapter": "第2章 线性规划"
  },
  {
    "course": "运筹学",
    "use": "先看",
    "blocker": "会填表，却不知道为什么要换基。",
    "title": "单纯形法原理",
    "url": "https://www.bilibili.com/video/BV1Uw411f7WM/?p=3",
    "author": "王树尧SJTU · P3",
    "time": "37:24",
    "practice": "说明入基变量增加时，哪几行会限制它。",
    "code": "or",
    "n": 15,
    "topic": "单纯形迭代",
    "chapter": "第2章 线性规划"
  },
  {
    "course": "运筹学",
    "use": "速查",
    "blocker": "已经学过，考前想回忆换基顺序。",
    "title": "单纯形法",
    "url": "https://www.bilibili.com/video/BV1m92xBNEZG/?p=3",
    "author": "乐X9 · P3",
    "time": "7:13",
    "practice": "合上视频口述一轮迭代，指出换基后必须更新的量。",
    "code": "or",
    "n": 16,
    "topic": "单纯形迭代",
    "chapter": "第2章 线性规划"
  },
  {
    "course": "数据结构与算法",
    "use": "先看",
    "blocker": "入栈下标经常差一。",
    "title": "栈和队列",
    "url": "https://www.bilibili.com/video/BV11N4y1W7QX/?p=2",
    "author": "AcKing信奥编程 · P2",
    "time": "15:16",
    "practice": "指定 top 的含义，手推空栈到第二次入栈。",
    "code": "ds",
    "n": 17,
    "topic": "栈的进出次序",
    "chapter": "第3章 栈和队列"
  },
  {
    "course": "复变函数与积分变换",
    "use": "先看",
    "blocker": "刚开始复习，模、辐角和指数形式分不清。",
    "title": "复数及其运算",
    "url": "https://www.bilibili.com/video/BV19M4y1L7hd/",
    "author": "小严是个老实人",
    "time": "20:42",
    "practice": "用两种形式写出负实轴上一点，说明辐角的取值约定。"
  },
  {
    "course": "复变函数与积分变换",
    "use": "速查",
    "blocker": "分不清不同阶极点该怎么求留数。",
    "title": "留数",
    "url": "https://www.bilibili.com/video/BV13NHy6PEuX/?p=6",
    "author": "张云翼_like · P6",
    "time": "19:41",
    "practice": "找一道分式，先判极点阶数，再从展开式核对留数。"
  },
  {
    "course": "复变函数与积分变换",
    "use": "速查",
    "blocker": "会背正变换表，却不会处理初值。",
    "title": "拉普拉斯变换",
    "url": "https://www.bilibili.com/video/BV13NHy6PEuX/?p=10",
    "author": "张云翼_like · P10",
    "time": "32:42",
    "practice": "挑一道课内微分方程，写出变换后的等式并代回初值。"
  },
  {
    "course": "模拟电子技术",
    "use": "例题",
    "blocker": "把静态工作点和交流增益混在一起。",
    "title": "基本放大电路分析",
    "url": "https://www.bilibili.com/video/BV1jp4y1F77C/",
    "author": "电气工程杨",
    "time": "16:51",
    "practice": "在同一张电路图上分别画直流通路和微变等效电路。"
  },
  {
    "course": "模拟电子技术",
    "use": "速查",
    "blocker": "分不清输入混合和输出取样。",
    "title": "负反馈的四种基本组态",
    "url": "https://www.bilibili.com/video/BV12j411a7Fd/",
    "author": "电气工程杨",
    "time": "6:41",
    "practice": "指出反馈从哪里取、回到哪里，再判断组态。"
  },
  {
    "course": "模拟电子技术",
    "use": "先看",
    "blocker": "不清楚哪个半周二极管导通。",
    "title": "整流电路与滤波电路",
    "url": "https://www.bilibili.com/video/BV1LK411B7hb/",
    "author": "mcoc-小马",
    "time": "37:01",
    "practice": "在原图上标两条电流路径，画出电容充放电时的波形。"
  },
  {
    "course": "概率论与数理统计",
    "use": "先看",
    "blocker": "已知条件变了，仍然沿用原来的分母。",
    "title": "随机事件与概率",
    "url": "https://www.bilibili.com/video/BV1VHev6yEyf/?p=1",
    "author": "张云翼_like · P1",
    "time": "26:17",
    "practice": "掷一枚公平骰子，已知偶数，列出新的样本空间再求大于 3 的概率。"
  },
  {
    "course": "概率论与数理统计",
    "use": "速查",
    "blocker": "看到单侧和双侧检验就混乱。",
    "title": "假设检验",
    "url": "https://www.bilibili.com/video/BV1VHev6yEyf/?p=8",
    "author": "张云翼_like · P8",
    "time": "15:26",
    "practice": "写出原假设与备择假设，画出拒绝域并用题意解释结论。"
  }
];
