# Multi-Platform SKU Template Generator

一个配置驱动的多平台 SKU 导入模板生成系统。项目用于个人作品集和面试展示，模拟从统一 SKU 数据源生成不同三方仓平台所需的 CSV 模板，并支持批量打包下载、任务记录和可视化演示。

本项目是通用脱敏版本，不包含公司真实接口、域名、通知配置或业务数据。

## 项目背景

跨境业务中，不同三方仓或物流平台对商品导入模板的字段要求不同。常见问题包括：

- 每个平台字段名称、字段顺序和必填规则不同。
- 同一个业务字段在不同平台有不同枚举值。
- 部分字段需要单位转换、申报价计算、品牌兜底等特殊逻辑。
- 如果每个平台单独写一套导出代码，后续新增平台和维护字段会越来越困难。

本项目把这些差异抽象为“模板配置 + 字段解析器 + 平台策略”，让新增平台更多依赖配置，只有少数特殊规则需要写代码。

## 技术栈

- 后端：Python、FastAPI、SQLite
- 前端：Vue 2、ElementUI、Axios
- 文件生成：CSV、ZIP
- 数据来源：脱敏 JSON 示例数据
- 配置来源：SQLite 模板配置表

## 架构图

```mermaid
flowchart LR
    user[User] --> vueApp[VueElementUI]
    vueApp --> api[FastAPI]
    api --> generator[TemplateGenerator]
    generator --> templateRepo[TemplateRepository]
    templateRepo --> sqliteDb[SQLiteConfigDB]
    generator --> parsers[FieldParsers]
    generator --> strategies[PlatformStrategies]
    generator --> csvWriter[CsvWriter]
    csvWriter --> zipFile[ZipPackage]
    generator --> jobRepo[GenerationJob]
```

## 功能列表

- 平台模板配置管理：通过数据库保存平台、模板版本和启用状态。
- 模板字段配置：支持字段顺序、导出列名、解析类型、解析 key、默认值和必填标记。
- 字段映射：支持按映射命名空间转换分类、属性等枚举值。
- 多平台生成：一次选择多个平台，分别生成 CSV。
- 平台策略：不同平台可以定制过滤和字段计算逻辑。
- 文件打包：多个 CSV 自动打包为 ZIP。
- 任务记录：记录每次生成的平台、SKU 数量、成功失败数量和结果。
- Web 演示：提供 SKU 预览、平台选择、生成结果和任务历史页面。
- 模板配置页面：维护平台模板主表，并可编辑模板字段明细。
- 字段映射配置页面：维护产品中心值到三方仓值的映射关系，支持搜索、编辑和批量删除。

## 核心设计

### 1. 配置驱动

项目使用三张模板配置表：

- `third_sku_import_template`：平台模板主表。
- `third_sku_import_template_field`：模板字段明细表。
- `third_sku_import_field_mapping`：字段映射表。

这些表兼容真实业务中的 `fba_` 前缀表结构。演示项目为了独立运行，使用 SQLite 并去掉了表名前缀。

### 2. 字段解析器

字段解析由 `parse_type` 决定：

- `direct`：直接从 SKU 数据取值，例如 `sku`、`goodsName`。
- `static`：输出固定值，例如固定备注。
- `mapping`：通过映射表转换，例如产品线转平台分类。
- `custom`：执行自定义逻辑，例如单位转换、申报价计算、是否含电。

### 3. 平台策略

平台差异放在策略类中：

- `YT`：保留所有 SKU，适合作为基础模板示例。
- `LE`：过滤配件 SKU，并将尺寸重量转换为英寸和磅。
- `EDA`：申报价设置最低值，模拟平台申报规则。

新增平台时，优先新增数据库配置；如果有特殊规则，再新增一个策略类。

### 4. 生成流程

```mermaid
flowchart TD
    startNode[Start] --> loadSku[LoadSampleSkus]
    loadSku --> selectPlatform[SelectPlatforms]
    selectPlatform --> loadConfig[LoadTemplateConfig]
    loadConfig --> applyStrategy[ApplyPlatformStrategy]
    applyStrategy --> parseFields[ParseFields]
    parseFields --> writeCsv[WriteCsv]
    writeCsv --> buildZip[BuildZip]
    buildZip --> saveJob[SaveGenerationJob]
    saveJob --> finishNode[Finish]
```

## 目录结构

```text
demo/multi-platform-sku-template-generator/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── config.py
│   │   └── main.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── nginx/
│   ├── public/
│   ├── src/
│   ├── Dockerfile
│   ├── package.json
│   └── babel.config.js
├── database/
│   ├── schema.sql
│   └── seed.sql
├── data/
│   └── sample-skus.json
├── output/
└── docker-compose.yml
```

## 本地运行

### 启动后端

```bash
cd demo/multi-platform-sku-template-generator/backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

后端地址：

```text
http://localhost:8000
```

API 文档：

```text
http://localhost:8000/docs
```

首次启动会自动创建 `backend/app.db`，并导入 `database/schema.sql` 和 `database/seed.sql`。

### 启动前端

```bash
cd demo/multi-platform-sku-template-generator/frontend
npm install
npm run serve
```

前端地址：

```text
http://localhost:8080
```

## 演示流程

1. 打开前端页面，先展示 SKU 数据预览。
2. 说明平台列表来自数据库模板配置。
3. 勾选 `YT`、`LE`、`EDA` 三个平台。
4. 点击“生成模板”。
5. 展示生成结果：每个平台一个 CSV，并提供 ZIP 下载。
6. 打开任务记录，说明任务记录了成功失败数量和结果。
7. 切换到“模板配置”，说明平台模板和字段明细如何影响导出列。
8. 切换到“字段映射配置”，说明 `category_YT` 这类映射代码如何把产品中心值转换为平台值。
9. 打开 `database/seed.sql`，说明字段配置如何落库。
10. 打开 `backend/app/core/strategies.py`，说明平台差异如何隔离。

## API 说明

- `GET /api/health`：健康检查。
- `GET /api/platforms`：获取启用平台模板。
- `GET /api/config-options`：获取平台、解析类型和映射类型选项。
- `GET /api/templates`：查询模板配置列表。
- `POST /api/templates`：新增或修改模板配置。
- `DELETE /api/templates/{template_id}`：删除模板配置。
- `GET /api/templates/{template_id}/fields`：查询模板字段。
- `POST /api/templates/{template_id}/fields`：保存模板字段。
- `GET /api/mappings`：查询字段映射配置。
- `POST /api/mappings`：新增或修改字段映射配置。
- `DELETE /api/mappings/{mapping_id}`：删除字段映射配置。
- `POST /api/mappings/batch-delete`：批量删除字段映射配置。
- `GET /api/skus`：获取脱敏 SKU 示例数据。
- `POST /api/generate`：按平台生成模板。
- `GET /api/jobs`：获取最近生成任务。
- `GET /api/download/{file_name}`：下载 CSV 或 ZIP。

## Docker 部署

项目已提供 Docker 部署配置：

- `backend/Dockerfile`：构建 FastAPI 后端镜像。
- `frontend/Dockerfile`：构建 Vue 静态资源，并使用 Nginx 托管。
- `frontend/nginx/default.conf`：代理 `/api`、`/docs` 和 `/openapi.json` 到后端服务。
- `docker-compose.yml`：一键启动前后端服务。

### 一键启动

```bash
cd demo/multi-platform-sku-template-generator
docker compose up -d --build
```

启动后访问：

```text
http://localhost:8080
```

后端 API 文档：

```text
http://localhost:8080/docs
```

后端也会直接暴露在：

```text
http://localhost:8000
```

### 数据持久化

Docker 模式下：

- SQLite 数据库保存到容器卷 `backend_data`，容器重启不会丢失。
- 生成的 CSV/ZIP 保存到宿主机 `output/` 目录。

如果想重置演示数据库：

```bash
docker compose down -v
docker compose up -d --build
```

### 停止服务

```bash
docker compose down
```

## 面试讲解稿

可以按下面方式介绍：

> 这个项目来自我在业务中遇到的一个典型问题：多家三方仓都需要 SKU 导入模板，但每个平台字段、枚举值、单位和特殊规则都不一样。如果每个平台都单独写导出逻辑，后续新增平台和改字段会很痛苦。
>
> 我把这个问题抽象成了配置驱动的模板生成器。平台模板、字段顺序、导出列名、解析方式、默认值和映射关系都存在数据库里。后端生成时先读取模板配置，再根据字段的解析类型调用不同解析器。通用字段直接取值，固定字段走 static，枚举字段走 mapping，特殊字段走 custom。
>
> 对于平台差异，我没有把判断散落在生成流程里，而是用了策略模式。比如某个平台需要过滤配件 SKU，某个平台要把厘米转换成英寸，某个平台申报价有最低值，这些都放在对应平台策略中。这样主流程保持稳定，新增平台时优先加配置，必要时再加策略。
>
> 这个项目还补了可演示的 Web 页面、模板配置页面、字段映射配置页面和任务记录。面试时我可以现场维护字段配置或映射值，再选择多个平台一键生成 CSV 和 ZIP，同时展示数据库配置如何影响导出结果。它体现的是我对业务变化、可维护性和扩展性的处理思路，而不是只写一个临时脚本。

## 可继续扩展

- 支持上传 Excel/CSV 作为 SKU 数据源。
- 支持 MySQL 数据库。
- 增加字段校验报告。
- 增加异步任务队列。
- 增加单元测试覆盖字段解析器和平台策略。
