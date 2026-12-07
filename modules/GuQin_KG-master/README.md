# Knowledge Graph Construction

The related code lives in the `KG_construct.rar` archive; details below.

## Extraction code
- `gu_batch.py`: set the input/output folders, prompt path, and model key

## Crawling code
- `Content_sp.py`: configure a proxy; output is JSON data

## Data conversion
- `transfer_to_textIntegrity.py`: convert JSON to structured text

## Data directory (data)
1. `links_data.csv`: all crawled link paths
2. `Raw Data` raw data:
   - `InfoTables` (structured data)
   - `WikiTables` (semi-structured data)
   - `textsIntegrity` (unstructured data)
3. `prompt` prompts:
   - `system prompt.txt` (unstructured-data prompt)
   - `WikiTable Prompt` (semi-structured-data prompt)
4. `data_total`: the final processed entity, attribute, and relation triples
5. `entities_ultimate`: entities grouped by category
6. `relation_id`: relation lists organized by category and entity id
7. `mysql数据库.txt`: MySQL database design file

> Import the `relation_id` and `entities_ultimate` data into Neo4j

# Visualization System

The system code lives in the `GQ_sys.rar` archive:

## Backend (Flask)
- Code is in the `app` folder
- Configuration file: `app/config`

### Required configuration:
1. Secret key
2. Neo4j graph database username and password
3. MySQL account, password, and database path
4. Mail service configuration (for password recovery):
   - SMTP server
   - Sender address
   - Mail authorization code

## Frontend (Vue)
- Code is in the `frontend` folder

## Starting the services
### Database services:
1. Neo4j service
2. MySQL service
3. Redis service

### Start the backend:
Run `python run.py` from the project root

### Start the frontend:
Run `npm run dev` in the `frontend` directory

> Note: start the backend first, then the frontend. The system runs at `http://localhost:5173/`
