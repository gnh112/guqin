# Migration from ODD MEI XML to MusicXML

All previously planned migration and refactoring tasks are complete.

## Changes Made

1. **Backend: replace the ODD MEI protocol with MusicXML 3.1**
   - Deleted `backend/pipeline/odd_xml_encoder.py` and created `backend/pipeline/musicxml_encoder.py`.
   - The new script generates standard `score-partwise` markup and maps each `<note>` to a precise `<step>` according to the numbered-notation digit (e.g. `5` maps to `G`).
   - Flattened the former ODD custom structure into `<lyrics>`:
     - `<lyric number="1">`: **right-hand technique**
     - `<lyric number="2">`: **string number**
     - `<lyric number="3">`: **hui position**
     - `<lyric number="4">`: **left-hand technique**
   - Adjusted the routes and bundled mock data in `app.py`, updated the reserved-spec documentation such as `todo.md`, and removed the outdated `lxml` validation against `odd.rng`.

2. **Frontend: parse and render standard MusicXML DOM**
   - Deleted the business-specific `OddXmlScoreRenderer.vue`.
   - Created and imported `MusicXmlScoreRenderer.vue`, using DOMParser instead of regex or an external engine for native XML parsing.
   - Restores the numbered-notation first line from standard `<step>` nodes and walks `<lyric>` to collect each numbered attribute, reconstructing the visual guqin layout (finger, hui, string, technique).
   - Renamed state fields in `App.vue`, e.g. `meiOddXml` -> `musicXml`, along with the corresponding UI text.

## Validation Results

- Ran the internal Python syntax check to ensure no indentation or import errors were introduced.
- Assertion checks on the generated `<note>` XML fragments confirm that four rows of `lyric` data are emitted correctly.

### Next, verify the integration:

1. **Start the backend**: `cd f:\AIcharacter\End\backend`, then run `python app.py` (listens on port 5000).
2. **Start the frontend**: in a new terminal, `cd f:\AIcharacter\End\frontend` and run `npm run dev` to start the Vite server.
3. **Preview in the frontend**: open the local address and click **[Load Mock XML and render]** in the top-right corner to request the modified MusicXML fake data. The right-hand pane should show the four layers of guqin jianzi information correctly parsed and stacked.

## Screenshot of successful rendering

The frontend component successfully parses the four levels of MusicXML lyric elements and lays them out horizontally, including high/low notes, augmentation dots, diminishing lines (eighth/sixteenth-note underlines), and bar lines:
![Full numbered-notation validation screenshot](./images/final_rendered_result.png)
