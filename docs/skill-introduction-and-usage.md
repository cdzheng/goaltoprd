# 目标转需求文档技能介绍与使用说明

## 1. 技能定位

`goal-to-prd` 用于把一句话业务目标、客户需求、截图或草图，快速转成结构化产品需求文档，并在需求确认后生成可交互的静态网页演示原型。

该技能是平台无关的工作流和脚本包，不绑定任何单一人工智能产品或开发工具。只要执行环境支持读取 Markdown、运行 Python 3.6+、并能用浏览器打开本地网页文件，就可以使用。

典型输入：

- “我想做一个扫码点餐小程序”
- “帮我做一个自动化渗透测试智能体”
- “按这张草图生成需求文档”
- “基于刚才的需求文档生成演示原型”

典型输出：

- 产品需求文档初稿，包含项目概述、目标用户、角色权限、功能需求、非功能需求、业务流程、页面规划、技术约束、验收标准
- 待确认问题清单
- 演示配置文件 `demo_config.json`
- 单文件网页演示原型

## 2. 目录结构

```text
goal-to-prd/
├── SKILL.md                         # 给人工智能助手或自动化执行器读取的核心技能指令
├── configs/                         # 演示配置文件
├── outputs/                         # 生成后的网页演示原型/需求文档输出
├── docs/                            # 人类可读说明文档
└── scripts/
    ├── generate_demo.py             # 网页演示原型生成器
    ├── validate_templates.py        # 模板与最小渲染校验
    ├── demo_presets.json            # 不同业务类型的页面/组件预设
    └── templates/                   # 5 套界面模板
```

## 3. 标准使用流程

### 3.1 生成产品需求文档初稿

把业务目标直接告诉人工智能助手或需求生成工具：

```text
帮我做一个会员积分商城
```

执行者应输出 9 大模块产品需求文档，并在结尾提出不超过 8 个关键确认问题。

### 3.2 迭代完善产品需求文档

用户回复平台、预算、核心功能、时间节点等信息后，执行者更新产品需求文档版本号，例如：

```text
平台做网页后台和微信小程序，预算 8 万，2 个月上线，必须有积分兑换、订单、后台商品管理。
```

### 3.3 生成演示原型

用户明确要求“生成演示 / 做个原型 / 出网页看看”后，执行者生成 `demo_config.json`，并执行：

```bash
python scripts/validate_templates.py
python scripts/generate_demo.py configs/demo_config.json
```

默认输出到：

```text
outputs/演示_<项目名>_<日期>.html
```

## 4. 演示配置说明

最小配置结构：

```json
{
  "projectName": "项目名称",
  "platform": "网页",
  "businessType": "业务类型",
  "description": "项目描述",
  "template": "console-dark",
  "pages": [
    {
      "id": "dashboard",
      "label": "工作台",
      "icon": "dashboard",
      "title": "工作台",
      "sections": [
        {
          "type": "stat-cards",
          "columns": 4,
          "cards": [
            {"label": "指标", "value": "128", "sub": "说明"}
          ]
        }
      ]
    }
  ]
}
```

支持的组件：

- `stat-cards`：指标卡片
- `data-table`：搜索/排序表格
- `form`：表单和提交反馈
- `chart-area`：柱状图、饼图、进度条
- `timeline`：流程和执行状态
- `tabs`：标签页
- `grid-cards`：卡片网格
- `list`：列表

## 5. 模板选择

| 模板 | 适用场景 |
|---|---|
| `console-dark` | 安全、运维、监控、安全运营中心、漏洞管理 |
| `enterprise-light` | 企业资源计划、客户关系管理、办公自动化、审批、内部管理系统 |
| `data-dashboard` | 商业智能、报表、分析看板、大屏 |
| `mobile-h5` | 小程序、移动网页、点餐、外卖、预约、面向消费者页面 |
| `saas-modern` | 在线软件服务、在线工具、协作平台、接口平台 |

生成配置前建议参考：

```text
scripts/demo_presets.json
```

该文件定义了不同业务类型应包含的页面、组件和质量提示。

## 6. 质量检查

每次交付演示原型前必须完成：

```bash
python -m py_compile scripts/generate_demo.py scripts/validate_templates.py
python scripts/validate_templates.py
python scripts/generate_demo.py configs/demo_config.json
```

还需要打开网页文件进行浏览器检查：

- 默认页面不是空白
- 所有 P0 页面可切换
- 表格搜索/排序可用
- 表单提交能弹出确认框
- 标签页能切换
- 控制台无脚本错误
- 页面没有乱码和未替换的 `{{...}}` 占位符

## 7. 安全边界

当业务属于安全测试、渗透测试、攻防演练、漏洞验证时，产品需求文档和演示原型只描述合法授权范围内的防御验证、风险治理、审批审计、整改闭环。

不要生成以下内容：

- 未授权目标测试能力
- 绕过、隐蔽、持久化能力
- 破坏性利用流程
- 可直接用于攻击的执行细节

## 8. 维护建议

- 新增模板时，必须包含 `manifest.json`、`scaffold.html`、`theme.css`、`components.js`
- 新增模板后必须运行 `scripts/validate_templates.py`
- 修改生成器后必须运行 `python -m py_compile`
- 示例配置放到 `configs/`
- 生成文件放到 `outputs/`
