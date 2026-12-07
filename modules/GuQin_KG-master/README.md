# 知识图谱构建

相关代码位于`KG_construct.rar`压缩包中，说明如下：

## 抽取代码
- `gu_batch.py`：需要设置输入输出文件夹、提示词路径和模型密钥

## 爬取代码
- `Content_sp.py`：需要设置代理，输出为json格式数据

## 数据转换
- `transfer_to_textIntegrity.py`：将json转为结构化文本

## 数据目录（data）
1. `links_data.csv`：所有爬取的链接路径
2. `Raw Data`原始数据：
   - `InfoTables`（结构化数据）
   - `WikiTables`（半结构化数据） 
   - `textsIntegrity`（非结构化数据）
3. `prompt`提示词：
   - `system prompt.txt`（非结构化数据提示词）
   - `WikiTable Prompt`（半结构化数据提示词）
4. `data_total`：最终处理完成的实体、属性和关系三元组
5. `entities_ultimate`：按类别分类的实体
6. `relation_id`：按类别和实体编号整理的关系列表
7. `mysql数据库.txt`：MySQL数据库设计文件

> 需将`relation_id`和`entities_ultimate`的数据导入Neo4j

# 可视化系统

系统代码位于`GQ_sys.rar`压缩包中：

## 后端（Flask）
- 代码位于`app`文件夹
- 配置文件：`app/config`

### 需要配置：
1. 安全密钥
2. Neo4j图数据库账号密码
3. MySQL账号、密码和数据库路径
4. 邮件服务配置（用于找回密码功能）：
   - SMTP服务器
   - 发件邮箱
   - 邮箱授权码

## 前端（Vue）
- 代码位于`frontend`文件夹

## 服务启动
### 数据库服务：
1. Neo4j服务
2. MySQL服务  
3. Redis服务

### 后端启动：
在项目根目录运行`python run.py`

### 前端启动：
在`frontend`目录运行`npm run dev`

> 注意：先启动后端服务，再启动前端服务。系统运行在前端服务器`http://localhost:5173/`
