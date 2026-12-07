# Boyajiepu: Automatic Recognition and Transcription of Guqin Jianzipu

This repository holds the final code of the graduation project "LLM-based Automatic Translation Algorithm and System Development for Guqin Scores". The project is complete and will not receive routine feature updates; the repository is kept as the final version for defense, reproduction, and demonstration.

The system uses a decoupled frontend/backend architecture: the backend uses Flask to chain YOLO visual detection, topology aggregation, LLM semantic transcription, and MusicXML/ScoreModel output; the frontend uses Vue 3 + Vite to present upload, the recognition flow, manual correction, and the final rendered score.

---

## Project status

- Current state: archived final version
- Update policy: no routine iteration, only necessary run instructions and code cleanup
- Thesis materials: kept locally under `论文支持/` (thesis-support); that directory is not uploaded to GitHub
- Remote repository: contains only the code, model entry points, test scripts, and documentation needed to run the project

---

## Core capabilities

- Upload a guqin jianzipu image and run the end-to-end recognition pipeline
- Detect jianzipu components using YOLO weights
- Support the multi-model SAHI slicing recall-first scheme documented in `Yolo/README.md`
- Topologically sort, spatially aggregate, and serialize the detected boxes into jianzi sequences
- Call an LLM to convert the jianzi structure into a structured transcription result
- Output both `music_xml` and a `score_model` that the frontend can render directly
- Frontend supports pipeline state display, local manual correction, re-inference, and final score rendering
- Test scripts can output detection images with red boxes to make the recognition flow easy to inspect

---

## Directory structure

```text
f:/AIcharacter/End/
├── backend/
│   ├── app.py
│   ├── best.pt
│   ├── requirements.txt
│   └── pipeline/
│       ├── cv_module.py
│       ├── topology_module.py
│       ├── llm_module.py
│       ├── musicxml_encoder.py
│       └── score_model_transformer.py
├── frontend/
│   ├── package.json
│   └── src/
│       ├── App.vue
│       ├── components/
│       └── utils/
├── Yolo/
│   ├── README.md
│   ├── reports/
│   ├── scripts/
│   └── weights/              # local weights directory, ignored and not uploaded
├── scripts/
│   ├── convert_llm_json_to_score_model.py
│   ├── git-sync.ps1
│   └── Use.md
├── test/
│   ├── run_backend_pipeline_test.py
│   └── *.py / sample test outputs
├── walkthroughs/
├── start_all.bat
├── todo.md
└── 论文支持/                 # local thesis-support materials, ignored and not uploaded
```

`论文支持/` (thesis-support) archives the former `周日志/` (weekly logs), `paper_assets/`, `thesis_materials_*`, and `相关文档/` (related documents) folders. They are no longer uploaded as repository content, to keep the GitHub repository from growing further.

---

## Backend pipeline

1. `cv_module.py`: runs YOLO/SAHI visual detection and outputs candidate boxes
2. `topology_module.py`: aggregates jianzi components by spatial position and produces sequences
3. `llm_module.py`: calls the LLM for semantic transcription reasoning
4. `musicxml_encoder.py`: generates MusicXML
5. `score_model_transformer.py`: generates the ScoreModel used for frontend rendering

Main endpoints:

- `POST /api/upload`: upload an image and run the full pipeline
- `GET /api/mock_pipeline`: load test data for frontend integration
- `POST /api/reflow`: regenerate the score from a corrected structure

---

## Running locally

### One-click start

From the project root:

```bat
start_all.bat
```

The script starts the Flask backend service and the Vite frontend service separately.

### Start the backend manually

```powershell
cd f:/AIcharacter/End/backend
F:\anaconda\envs\pytorch\python.exe -m pip install -r requirements.txt
F:\anaconda\envs\pytorch\python.exe app.py
```

Default backend address:

```text
http://127.0.0.1:5000
```

### Start the frontend manually

```powershell
cd f:/AIcharacter/End/frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Frontend address:

```text
http://127.0.0.1:5173/
```

---

## YOLO weights

- `backend/best.pt`: default YOLO weight entry point available to the backend
- `Yolo/weights/`: local multi-model weights directory, added to `.gitignore`
- `Yolo/README.md`: documents the recall-first YOLO scheme and scripts used for the final tests

If you want the multi-model SAHI fusion scheme, prepare local weights as described in `Yolo/README.md`; for a basic demo the backend prefers the default weights currently available.

---

## Tests

Backend pipeline test:

```powershell
cd f:/AIcharacter/End
F:\anaconda\envs\pytorch\python.exe test/run_backend_pipeline_test.py
```

The script runs the recognition flow on a test image and writes result images under `test/pipeline_test_outputs/`. Detection boxes are drawn as red rectangles without class names.

ScoreModel and endpoint tests:

```powershell
cd f:/AIcharacter/End
F:\anaconda\envs\pytorch\python.exe -m unittest discover -s test -p "test_score_model_transformer.py"
F:\anaconda\envs\pytorch\python.exe -m unittest discover -s test -p "test_app_score_model.py"
F:\anaconda\envs\pytorch\python.exe -m unittest discover -s test -p "test_score_model_script.py"
```

Frontend build:

```powershell
cd f:/AIcharacter/End/frontend
npm run build
```

---

## Uploading to Git

The project keeps a one-command commit script:

```powershell
git sync
```

It prompts for a commit message, then stages, commits, and pushes the current branch automatically. The script does not sync the remote automatically; if you really need to pull remote updates first, use:

```powershell
git sync -PullFirst
```

See `scripts/Use.md` for details.

The current `.gitignore` excludes:

- `论文支持/`
- `周日志/`
- `paper_assets/`
- `相关文档/`
- `thesis_materials_*/`
- `Yolo/weights/`
- frontend and backend dependencies, runtime caches, uploaded files, and temporary logs

---

## Final version notes

This repository now focuses on the system code itself and a reproducible run procedure. Thesis-writing support materials remain local under `论文支持/` and no longer enter the GitHub repository; thesis-support directories that already exist in the remote history are removed from the remote with this final commit.
