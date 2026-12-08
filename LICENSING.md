# Licensing & Engineering Support

**English** | [简体中文说明见下方 ↓](#授权说明简体中文)

`Abaqus Agent` is dual-licensed under **AGPL-3.0-or-later** and a **Commercial Licence**.
All pricing is published transparently on this page — no *"contact sales for a quote"*.

- **Direct Contact**: `zhaoshaofeng892@gmail.com` | **Telegram (Instant Async)**: [@Aboutxx1](https://t.me/Aboutxx1)

---

## 1. Most Users Do Not Need to Buy a Licence

Using `abaqus_agent` under **AGPL-3.0** is **100% free**, including inside commercial companies:

- Running simulations internally, post-processing `.odb` results, and delivering reports/models to your clients triggers **zero** AGPL obligation (AGPL governs the software code itself, never the simulation outputs).
- Modifying it for internal company workflows, research, teaching, or publishing papers is completely free.

You only need a paid **Closed-Source Commercial Licence** in two narrow cases:
- **Case A — Closed-Source Redistribution**: Shipping `abaqus_agent` (or a derivative) inside a proprietary product outside your organization without providing source code.
- **Case B — Hosted Network / SaaS Service**: Offering a modified/hosted `abaqus_agent` over a network without offering users the corresponding source code (AGPL §13).

---

## 2. Fixed-Scope Abaqus Engineering Support & Custom Pipelines (USD)

If you use `abaqus_agent` internally under AGPL and simply want fast, solver-verified hands-on engineering help from the author, **no enterprise licence is needed**:

| Service | Scope & Deliverables (Verified on Real Abaqus 2020–2025) | Fixed Price (USD) |
|---|---|---|
| **1v1 MCP Setup or Convergence Rescue** | End-to-end Abaqus 2020–2025 (Py2.7) + Cursor/Claude MCP setup, **or** root-cause repair of one stubborn non-converging `.inp`/`.msg` (verified `.sta` + `ALLAE/ALLIE` energy check + exact patch diff) | **$149 – $199** |
| **Experimental Curve Calibration** | Nonlinear / cyclic hysteresis / pinching / contact / CDP / subroutine parameter calibration against lab test CSV + runnable `.inp`/`.py` + quantitative peak/energy error plots | **$399 – $699** |
| **Custom Parametric / ODB / Surrogate Pipeline** | Automated multi-case `.inp` batch sweep, portable Abaqus Python `.odb` KPI extractor, or fast surrogate model pipeline (full source included) | **$999+** |

- **How it works (Proof before handoff)**: Send your `.msg`/`.sta` tail or brief via **Telegram [@Aboutxx1](https://t.me/Aboutxx1)**, email `zhaoshaofeng892@gmail.com`, or **[stylefuse.top/abaqus-pro](https://stylefuse.top/abaqus-pro/?lang=en)**. You receive a concrete physical root-cause assessment and fixed quote within 4 hours, and verified convergence/overlay plots before final settlement (Upwork Direct Contract / wire / invoice supported).

---

## 3. Closed-Source Commercial Licences (Cases A & B Only)

Per single legal entity, unlimited internal seats and machines (effective 2026-08-01):

| Licence Tier | Coverage | Price (USD / CNY) |
|---|---|---|
| **Embedded Licence** | Closed-source distribution in one product line, or one hosted network service (includes 1 year of updates) | **$8,500 / yr** (`¥60,000 / 年`) |
| **Enterprise Licence** | Unlimited product lines and hosted services, subsidiaries included (includes 1 year of updates) | **$21,000 / yr** (`¥150,000 / 年`) |
| **Perpetual Buyout** | Permanent closed-source right to the version current at signing (excludes future major versions) | **$42,000 one-off** (`¥300,000 一次性`) |
| **Priority Support SLA** *(optional add-on)* | 4-business-hour first response & Abaqus version compatibility troubleshooting | **$5,800 / yr** (`¥40,000 / 年`) |

> **Important Note on Solver Licensing**: A commercial licence covers *this repository's code only*. It grants no rights to any commercial FEA solver — Abaqus® is licensed separately by Dassault Systèmes. This toolkit neither bundles nor redistributes Abaqus; it invokes the user's own local installation (`BYOL`). Free for academic institutions and registered open-source non-profits even in Cases A & B — just email us.

---

<a id="授权说明简体中文"></a>

# 授权说明（简体中文）

Abaqus Agent 采用 **AGPL-3.0-or-later + 商业授权** 的双许可模式。
本页把价格和联系方式直接写出来，不搞"联系我们获取报价"。

**联系方式**：`zhaoshaofeng892@gmail.com`（主题请写 `[授权]` 或 `[排障]`）｜ Telegram：[@Aboutxx1](https://t.me/Aboutxx1)

---

## 先说一件事：多数人不需要买

AGPL 常被过度解读成"碰了就得开源"。它不是。按 AGPL 使用本项目是**完全免费**的，
包括商业环境。以下情形你**不需要**任何付费授权：

- 在你公司内部用它跑仿真、出报告、交付给你的客户 —— 报告和结果是你的，
  AGPL 管的是软件本身，不是软件算出来的东西
- 修改它、自己内部部署，只要愿意把源码给**用它的那些人**（内部部署时，
  这通常意味着给同事一个内网 Git 地址就满足了）
- 研究、教学、写论文、录教程
- fork 出去继续以 AGPL 开发

只有下面两种情况才需要商业授权。如果你不属于这两类，请不要花这个钱。

---

## 什么情况需要商业授权

**情形 A —— 闭源分发**
你要把本项目（或其修改版、或包含它的产品）交付到你公司之外，同时**不愿意**
向接收方提供完整对应源码。典型场景：把它嵌进你自己卖的软件、打包进设备、
作为交付物给甲方而不带源码。

**情形 B —— 对外提供网络服务**
你要把它做成别人通过网络使用的服务（SaaS、内部平台对外开放、API），
同时**不愿意**向这些使用者提供完整对应源码。这是 AGPL 第 13 条的适用场景，
也是它和 GPL 的唯一实质区别。

商业授权解除的正是这两条义务：你可以闭源分发、闭源托管，不必公开你的修改。

---

## 价格（国内人民币标准）

### A. 个人 / 课题组 / 工程团队按单技术服务（无需购买企业闭源授权）

如果你只是希望在自己机器上快速落地，或解决手头卡死的非线性模型，**不需要**购买下方的闭源商业授权，按单明码标价（支持闲鱼平台担保交易 / 微信 / 对公）：

| 服务项 | 覆盖范围 | 价格 |
|---|---|---|
| **1v1 环境部署 / 单模型不收敛急救** | Abaqus 2020–2025（Py2.7）+ MCP 配通，或单个 `.inp` 卡死真机调通 + 能量校验 + 修改清单 | **¥199 / 次** |
| **非线性试验曲线对标标定** | 滞回/骨架/峰值/刚度退化对齐实测数据，含可算 `.inp`、高清对比图与 15 分钟逻辑讲解 | **¥799（单工况）/ ¥1,699（多工况统一本构）** |
| **批量参数化 / 代理模型定制流水线** | 定制批量 `.inp` 扫参、ODB KPI 提取或实时代理模型（含源码交付） | **¥1,999 起** |

在线提交与案例参考：[https://stylefuse.top/abaqus-pro/](https://stylefuse.top/abaqus-pro/) ｜ 邮箱：`zhaoshaofeng892@gmail.com`

---

### B. 闭源商业授权（仅适用于上述情形 A / B）

以下价格自 2026-08-01 起有效，按**单一法人实体**计，不限内部使用人数、不限机器数。

| 授权 | 覆盖范围 | 价格 |
|---|---|---|
| **嵌入授权** | 一条产品线的闭源分发，或一个对外网络服务。含一年内的版本升级 | **¥60,000 / 年** |
| **企业授权** | 不限产品线与服务数量，含子公司。含一年内的版本升级 | **¥150,000 / 年** |
| **买断** | 签约时最新版本的永久闭源使用权，不含后续版本 | **¥300,000 一次性** |
| **支持 SLA**（可选，需先有上述任一授权） | 工作日 4 小时内首次响应，含版本兼容性问题定位 | **¥40,000 / 年** |

附带说明：

- 授权覆盖**本仓库的代码**。它不给你任何求解器的授权 —— Abaqus 的授权你要向
  Dassault Systèmes 买。本项目只是定位并调用它（见 NOTICE），不分发、不捆绑
  任何求解器
- 年费到期不续：已交付的版本可以继续用，停止获得新版本
- 学术机构、注册在案的开源非营利项目：情形 A/B 也免费，写邮件说明用途即可
- 需要发票、需要中文书面合同、需要走对公 —— 都可以，邮件说明

---

## 贡献者须知（inbound = Apache-2.0）

向本仓库提交的代码按 **Apache-2.0** 授权（见 `CONTRIBUTING.md`），而项目对外
以 AGPL-3.0-or-later 发布。这是刻意的：Apache-2.0 第 2 条授予再许可权，
因此不需要你签 CLA、不需要转让版权，而项目方仍可提供上面的商业授权。

你的贡献同时永远保留在 Apache-2.0 之下，任何人都可以从原始提交处按 Apache-2.0
取用。历史与致谢见 `NOTICE`。

---

## 其它许可证

- `schema/`、`cases/`、`examples/` 是 **Apache-2.0**（见 `NOTICE`）。
  对接用的契约必须能被自由抄走，否则没人会来对接
- 公开发布的课程与文章材料是 **CC BY 4.0**，署名即可转载。这些内容不在本仓库内
- 第三方组件见 `THIRD_PARTY_NOTICES.md`
