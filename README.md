# 📊 代码流程图生成工具

自动解析 **Python / C / C++ / Java** 源代码，生成符合 **ISO 5807 / GB/T 1526** 标准的交互式流程图。

## 功能特性

- 🖥️ **代码编辑器** — 支持 4 种语言语法高亮
- 🔄 **自动解析** — 基于 tree-sitter AST 分析控制流（if/else、for、while、switch）
- 📈 **交互式流程图** — React Flow 渲染，支持拖拽、缩放、平移、小地图
- 🎨 **标准化节点** — 严格遵循 ISO 5807 图形符号规范：

| 节点类型 | 图形 | 颜色 | 说明 |
|---------|------|------|------|
| 起止符 | 椭圆 | 🟢 绿 / 🔴 红 | 流程开始 / 结束 |
| 处理符 | 矩形 | 🔵 蓝 | 赋值、声明、运算 |
| 判断符 | 菱形 | 🟠 橙 | if/else、循环条件 |
| 输入输出 | 平行四边形 | ⚪ 灰 | printf/cout/print 等 |

- 🏷️ **分支标注** — 判断节点出口标注 Y（是）/ N（否），循环回线标注 loop
- 📐 **直角流程线** — smoothstep 正交走线，dagre DAG 自动布局
- 📤 **导出** — PNG / SVG 一键下载

## 技术栈

| 层 | 技术 |
|---|------|
| 前端框架 | React 19 + Vite + TypeScript |
| 流程图 | React Flow (@xyflow/react) + dagre 布局 |
| 后端框架 | Python FastAPI + uvicorn |
| 代码解析 | tree-sitter-languages（统一 4 种语言 AST） |

## 项目结构

```
├── frontend/                    # React 前端
│   └── src/
│       ├── main.tsx             # 入口
│       ├── App.tsx              # 主布局（左右分栏）
│       ├── App.css              # 样式
│       ├── types/index.ts       # 类型定义 + 示例代码
│       ├── api/index.ts         # API 客户端
│       └── components/
│           ├── CodeEditor.tsx   # 代码编辑器
│           ├── FlowchartView.tsx # 流程图渲染 + 导出
│           └── Toolbar.tsx      # 语言选择 + 生成按钮
├── backend/                     # Python 后端
│   ├── main.py                  # FastAPI 入口（含静态文件托管）
│   ├── models.py                # 请求/响应模型
│   └── parsers/
│       ├── base.py              # 通用 AST 遍历 → 流程图
│       ├── python_parser.py     # Python 解析器
│       ├── c_parser.py          # C 解析器
│       ├── cpp_parser.py        # C++ 解析器
│       └── java_parser.py       # Java 解析器
└── README.md
```

## 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+（仅开发时需要）

### 安装与启动

```bash
# 1. 克隆项目
git clone https://github.com/iking114514/code-flowchart.git
cd code-flowchart

# 2. 安装后端依赖
cd backend
pip install -r requirements.txt

# 3. 启动服务（同时托管前端 + API）
uvicorn main:app --host 0.0.0.0 --port 8000
```

浏览器打开 **http://127.0.0.1:8000** 即可使用。

### 开发模式

前后端分离开发，支持热更新：

```bash
# 终端 1：后端
cd backend
uvicorn main:app --reload --port 8000

# 终端 2：前端
cd frontend
npm install
npm run dev
```

打开 **http://localhost:5173**

## 使用说明

1. 选择语言（Python / C / C++ / Java）
2. 在左侧编辑器中编写或粘贴代码
3. 点击 **⚡ 生成流程图**
4. 右侧显示交互式流程图，可拖拽、缩放
5. 点击 **🖼️ PNG** 或 **📐 SVG** 导出图片

## API 接口

### `POST /api/parse`

请求：
```json
{
  "language": "python",
  "code": "def foo(x):\n  if x > 0:\n    return 1\n  return 0"
}
```

响应：
```json
{
  "success": true,
  "flowchart": {
    "nodes": [
      { "id": "n1", "type": "start",    "label": "foo" },
      { "id": "n2", "type": "decision", "label": "if (x > 0)" },
      { "id": "n3", "type": "end",      "label": "return 1" },
      { "id": "n4", "type": "end",      "label": "return 0" }
    ],
    "edges": [
      { "source": "n1", "target": "n2" },
      { "source": "n2", "target": "n3", "label": "Y" },
      { "source": "n2", "target": "n4", "label": "N" }
    ]
  }
}
```

## 流程图绘制标准

本项目严格遵循以下标准：

- **ISO 5807:1985** — 信息处理流程图符号规范
- **GB/T 1526-1989** — 国内等同采用标准

核心要点：
- ✅ 起止符椭圆、处理符矩形、判断符菱形、输入输出平行四边形
- ✅ 判断节点分支线标注 Y（是）/ N（否）
- ✅ for 循环分解为 [初始化] → ◇判断 → [循环体] → [递增] → 回线
- ✅ while 循环：◇判断 → Y:[循环体] → 回线，N:出口
- ✅ 直角流程线（smoothstep），DAG 自动布局
- ✅ 流程方向统一从上到下

## 许可证

MIT
