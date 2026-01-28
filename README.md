# 空之轨迹FC 导力器计算器 (Sora no Kiseki FC Orbment Calculator)

这是一个用于《英雄传说：空之轨迹FC》的导力器（Orbment）魔法计算工具。

## 功能介绍

本项目提供了一个Web界面，允许用户：

*   **配置导力器**：为不同的角色安装各种导力回路（Quartz）。
*   **计算魔法**：根据安装的回路自动计算出可使用的导力魔法（Arts）。
*   **属性统计**：查看当前配置下的有效属性值（Effective Stats）。
*   **辅助验证**：验证特定插槽是否可以安装指定的回路。
*   **配装建议**：根据想要使用的魔法，自动推荐导力器配置方案（Solver功能）。

## 项目结构

```
sora-no-kiseki-1st/
├── backend/            # 后端代码 (Python/FastAPI)
│   ├── logic.py        # 核心计算逻辑
│   ├── server.py       # API 服务器
│   └── solver.py       # 配装求解器
├── frontend/           # 前端代码 (HTML/CSS/JS)
│   ├── index.html      # 主界面
│   ├── app.js          # 前端逻辑
│   └── style.css       # 样式表
├── raw_data/           # 原始数据文件
├── run_server.bat      # 启动脚本
└── requirements.txt    # (可选) 依赖列表
```

## 环境要求

*   Python 3.8 或更高版本
*   现代 Web 浏览器

## 安装与运行

1.  **克隆项目**
    ```bash
    git clone https://github.com/OkamiFeng/Sora-no-Kiseki-FC-Orbment-Calculator.git
    cd sora-no-kiseki-1st
    ```

2.  **安装依赖**
    如果您没有创建虚拟环境，建议先创建一个：
    ```bash
    python -m venv .venv
    # Windows 激活
    .venv\Scripts\activate
    # Linux/Mac 激活
    # source .venv/bin/activate
    ```
    
    安装必要的 Python 包：
    ```bash
    pip install fastapi uvicorn
    ```

3.  **启动服务器**
    
    **方法一：使用批处理脚本 (Windows)**
    直接双击运行 `run_server.bat`。

    **方法二：命令行启动**
    在项目根目录下运行：
    ```bash
    python backend/server.py
    ```
    或者使用 uvicorn 直接运行：
    ```bash
    uvicorn backend.server:app --reload
    ```

4.  **访问应用**
    服务器启动后，打开浏览器访问：
    `http://127.0.0.1:8000/frontend/index.html` 
    (注意：如果使用 `backend/server.py` 启动，可能会直接提供静态文件服务，请参考控制台输出的地址。通常建议直接打开 `frontend/index.html` 或者通过通过后端API挂载的静态路径访问，具体取决于 `server.py` 的配置。本项目目前建议后端运行在 `localhost:8000`，前端直接通过浏览器打开文件或通过简单的HTTP服务器托管，但在 `server.py` 中似乎配置了CORS允许跨域。)

## 开发说明

*   后端采用 **FastAPI** 框架。
*   前端为原生 **HTML/CSS/JavaScript**。
*   核心数据位于 `backend/logic.py` 或数据文件中。
