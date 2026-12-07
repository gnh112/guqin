# Boyajiepu Overall Progress and File Checklist

This document is a detailed description of the complete file structure of the Boyajiepu project, its development progress, and the follow-up tasks you still need to complete.

---

## 📂 Part 1: Full file checklist and what each file does

The project consists of two largely independent services, frontend and backend, plus related project documents. The directories and files are described below.

### 1. Root-level files
- **`README.md`**: project user manual. Covers the basic introduction, an architecture overview, reserved endpoints, and detailed guides for starting the frontend and backend separately.
- **`todo.md`**: follow-up tasks for the backend algorithm integration. It is also the direct source and detailed guidance for the "missing work" described in this checklist.

### 2. Backend service (`backend/`)
The backend runs on Flask. It receives requests from the frontend, calls the algorithm pipeline, and returns a renderable MusicXML structure.
- **`app.py`**: backend entry point with the core routes. It configures CORS for frontend communication and exposes two endpoints, `/api/process_image` (real algorithm call) and `/api/mock_pipeline` (test channel), and also handles exceptions to prevent crashes.
- **`best.pt`**: core YOLO weight file (YOLOv8 or another version) containing the detection network features you trained for guqin jianzi components (radicals, parts, etc.).
- **`requirements.txt`**: Python dependency list. Records every third-party library the backend needs (`flask`, `flask-cors`, `ultralytics`, `requests`, etc.).
- **`static/uploads/`**: cache and storage area for user-uploaded images. Images are saved to the server disk to avoid potential data corruption or exceptions from handling Base64 directly.
- **`venv/`**: local Python virtual environment. It keeps the project's dependencies isolated so they do not affect other Python projects on your machine.
- **`pipeline/`**: end-to-end core scheduling pipeline (**the key part**):
  - **`cv_module.py`** (Module A): computer-vision perception. Loads the `best.pt` weights and runs the detection model.
  - **`topology_module.py`** (Module B): spatial topology clustering. Merges scattered components detected by YOLO (e.g. separate boxes for "大", "九", "勾") into one semantically related guqin jianzi character.
  - **`llm_module.py`** (Module C): large language model (LLM) transcription. Builds a prompt from the clustered semantic components and calls an LLM (ChatGPT or a domestic model) to infer pitch and duration and decide bar lines, producing a JSON logic sequence.
  - **`musicxml_encoder.py`** (Module D): XML generation. Reassembles the logic data emitted by the LLM into a long string that follows the international MusicXML specification and embeds the detailed jianzi breakdown for frontend rendering.

### 3. Frontend (`frontend/`)
A high-performance, polished visual interface built with Vue 3 + Vite.
- **`package.json` & `package-lock.json`**: Node.js project files. Contain the frontend dependency tree and locked versions, plus run scripts (`npm run dev`).
- **`index.html`**: single-page HTML entry point; Vite injects the built Vue code here.
- **`tailwind.config.js` & `postcss.config.js`**: Tailwind CSS configuration, defining the responsive and atomic styling system.
- **`vite.config.js`**: Vite bundling and dev-server configuration.
- **`src/`**: Vue source directory:
  - **`main.js`**: mounts the Vue app and registers global styles.
  - **`index.css`**: global base style pool, including Tailwind directives.
  - **`App.vue`**: top-level layout (image uploader on the left, parsing/rendering result on the right), controlling global state and upload events.
  - **`components/MusicXmlScoreRenderer.vue`**: ★ **the core frontend component - a renderer built in-house with no third-party rendering engine.** It uses Flex containers and CSS to lay out the backend XML precisely in both the horizontal and vertical dimension (for the stacked guqin jianzi annotations, duration lines, bar lines, and dotted notes), producing the final score.

### 4. Other structure
- **`walkthroughs/`**: holds layout preview images (e.g. `final_rendered_result.png`) and process documentation.

---

## 🚀 Part 2: Overall project progress

As an end-to-end demo system, the **shell architecture (the heavy lifting) is 100% complete.**

**Core milestones achieved:**

1. **Frontend/backend decoupling and communication:** Vue frontend and Flask backend work together end to end. Image cross-origin transfer, JSON/XML serialization and deserialization, and error-safe responses are all in place.
2. **Polished frontend skeleton:** a dark geek-style interface with excellent UX. Supports drag-and-drop image upload with feedback and full-pipeline progress animation (showing messages such as "uploading..." and "recognizing...").
3. **Native dependency-free rendering engine:** the in-house `MusicXmlScoreRenderer.vue` is the key achievement. It renders MusicXML, a complex cross-platform music format, using native Vue directives and modern CSS Flexbox, aligning the four vertical layers of guqin jianzi (right-hand technique, string, hui, left-hand technique) with standard numbered notation.
4. **Backend pipeline backbone:** all four module interfaces in the `pipeline` have standard contracts: what data goes in and what comes out is fixed. High-quality hard-coded mock data proves the backend-to-frontend rendering is 100% workable and looks good.

---

## 🛠️ Part 3: What is still missing and what you need to do

The current **bottleneck is replacing the core backend algorithms**. The system is a good-looking, runnable **"shell demo"**: all algorithm output comes from hard-coded mock dictionaries, and it cannot yet transcribe different real images dynamically.

**To turn the system into a complete version suitable for real use and defense, you need to do the coding and model integration below:**
*(all work is under `backend/pipeline/`)*

### Task 1: Inject your visual eyes (replace YOLO)
The detection weights cannot live in code, so:
1. Copy your trained model weight file over `backend/best.pt` (or the corresponding path).
2. Open `backend/pipeline/cv_module.py`.
3. Remove the dictionary returned at the top of the file, import with `from ultralytics import YOLO` (make sure it is installed via pip), and load with `model = YOLO('best.pt')`.
4. In `detect_components(image_path)`, run the real `model.predict(image_path)`, extract box coordinates `[x1, y1, x2, y2]` and the class label from the result, and return them in the list-of-dicts JSON format the code expects.

### Task 2: Develop your spatial clustering algorithm (custom topology)
YOLO currently detects separate boxes for "大", "九", "勾". We need to combine them.
1. Open `backend/pipeline/topology_module.py`.
2. It currently contains mock data too. Write spatial matching and merging code suited to your research: if several components have close centers and a sensible structural relationship, treat them as one component (cluster).
3. Group the boxes into a "group" of components written together (one complete note unit) and return the encapsulated result.

### Task 3: Give the system real intelligence (connect an LLM API)
1. In `backend/pipeline/llm_module.py`, prepare a real API key from any provider (e.g. Qwen, DeepSeek, GPT-4, or Zhipu).
2. Use Python's `requests` to send streaming or block requests to the real endpoint.
3. **Write the critical prompt**: based on the text components organized by the topology step, ask the model: "In this scenario, under standard tuning, what are the pitches and durations of these jianzi symbols?"
4. Force the model to return JSON only, since you will `json.loads` the result into the strict structure the renderer expects.

### Task 4: (Optional) strict format validation
The project is essentially done once the transcription logic works. For extra polish:
add `lxml` parsing at the end of `backend/pipeline/musicxml_encoder.py` and load the real MusicXML standard schema (XSD), so that occasional model output errors are caught early instead of breaking the frontend.

***

**Conclusion:**
Follow the four steps above and plug your validated model scripts into the four `pipeline` modules (fill in the blanks), and the end-to-end prototype will perform full dynamic transcription in a real environment. Good luck with your defense.
