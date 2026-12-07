# Boyajiepu TODO

The frontend/backend skeleton and the core rendering pipeline are complete. To give the system real AI inference, the four core modules below still need their **real logic swapped in**.

All changes happen under `backend/pipeline/`.

## 1. Module A: plug in your own YOLO detection weights
**Target file**: `backend/pipeline/cv_module.py`

- [ ] **Copy the weights**: put your trained YOLO weight file (e.g. `best.pt`) into the `backend/` directory (or a subdirectory such as `backend/assets/`).
- [ ] **Change the code**:
  - Import `from ultralytics import YOLO` at the top of `cv_module.py`.
  - Instantiate the model: `model = YOLO('path/to/your/weights.pt')`.
  - Remove the hard-coded dictionary returned by the mock.
  - Call the model inside `detect_components`: `results = model(image_path)`.
  - Convert the bounding boxes (`boxes.xyxy`) and classes (`boxes.cls`) in `results` to the required return format: `[{"class": "大", "bbox": [x1, y1, x2, y2], "conf": 0.95}, ...]` (the `class` values are jianzi component labels such as "大" (big finger), "九" (ninth hui), "勾" (gou stroke)).

## 2. Module B: implement real spatial topology
**Target file**: `backend/pipeline/topology_module.py`

- [ ] **Design the algorithm**: take the independent component boxes produced by YOLO (e.g. the coordinates of "大", "九", "勾").
- [ ] **Merge character sets**: cluster the radicals/parts that belong to the same jianzipu character, using Euclidean distance between box centers or overlap.
- [ ] **Change the code**:
  - Remove the fake `parsed["group_1"]` data.
  - Write your spatial clustering loop and output the structured merged-result dictionary.

## 3. Module C: hook up LLM transcription
**Target file**: `backend/pipeline/llm_module.py`

- [ ] **Prepare an API key**: obtain an API key if you use ChatGPT, Zhipu GLM, Qwen, or a similar model.
- [ ] **Compose the prompt**: build a system prompt from the input `topology_json`. For example: "You are a guqin transcription expert. Here are jianzipu recognition results {topology_json}; using the standard tuning, infer their numbered-notation pitches and durations."
- [ ] **Change the code**:
  - In `infer_pitch_duration`, call the LLM chat endpoint with `requests` or the official SDK.
  - Parse the returned text. It is strongly recommended to force JSON output via the prompt so it deserializes into the list the backend generator expects (supporting measure breaks, octaves, and four technique fields): `[{"pitch": "1", "octave": "4", "duration": "4", "action": "勾", "string": "一", "position": "九", "finger": "大", "new_measure": true}]`.

## 4. Module D: MusicXML rendering and validation (optional)
**Target file**: `backend/pipeline/musicxml_encoder.py`

- [ ] **Prepare a schema**: (optional) save the MusicXML 3.1 DTD or XSD file in the backend.
- [ ] **Add validation (code changes)**:
  - Install lxml: `pip install lxml`
  - Validate strictly with `lxml.etree`.
  - Check that fields such as lyrics in the generated MusicXML combine the jianzipu data legally.

---

## ✅ Final end-to-end test
Once the four steps above (or at least the first three) are done:
1. Restart the Flask backend service.
2. Make sure the Vite frontend service is running.
3. Open the browser and this time do **not** click the Mock button in the top-right corner.
4. Drag one of your own guqin score images into the dashed box on the left and click **[Start end-to-end parsing]**.
5. Watch the full pipeline from real YOLO to LLM inference, and finally see the real transcribed score rendered on the right.
