package com.ruoyi.web.controller.guqin;

import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.*;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/guqin/recognizer")
public class RecognizerController extends BaseController {

    private final RestTemplate restTemplate = new RestTemplate();
    private static final String PYTHON_URL = "http://localhost:5002";

    @PostMapping("/upload")
    public AjaxResult uploadImage(@RequestParam("image") MultipartFile file) {
        try {
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.MULTIPART_FORM_DATA);
            
            MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
            body.add("image", new ByteArrayResource(file.getBytes()) {
                @Override
                public String getFilename() {
                    return file.getOriginalFilename();
                }
            });
            
            HttpEntity<MultiValueMap<String, Object>> requestEntity = 
                new HttpEntity<>(body, headers);
            
            ResponseEntity<String> response = restTemplate.postForEntity(
                PYTHON_URL + "/upload",
                requestEntity,
                String.class
            );
            
            return success(response.getBody());
        } catch (Exception e) {
            // 模拟返回
            Map<String, Object> result = new HashMap<>();
            result.put("filename", file.getOriginalFilename());
            result.put("sequence", "勾 挑 抹 剔 托 擘（模拟数据）");
            result.put("music_xml", "<?xml version=\"1.0\"?><score-partwise>模拟乐谱数据</score-partwise>");
            return success(result);
        }
    }

    @GetMapping("/mock")
    public AjaxResult mockPipeline() {
        try {
            ResponseEntity<String> response = restTemplate.getForEntity(
                PYTHON_URL + "/mock_pipeline", String.class);
            return success(response.getBody());
        } catch (Exception e) {
            Map<String, Object> result = new HashMap<>();
            result.put("sequence", "大指 勾 挑 抹 剔 托 擘（模拟数据）");
            result.put("music_xml", "<?xml version=\"1.0\"?><score-partwise>模拟乐谱数据</score-partwise>");
            return success(result);
        }
    }

    @PostMapping("/reflow")
    public AjaxResult reflow(@RequestBody String data) {
        try {
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            
            HttpEntity<String> requestEntity = new HttpEntity<>(data, headers);
            ResponseEntity<String> response = restTemplate.postForEntity(
                PYTHON_URL + "/reflow",
                requestEntity,
                String.class
            );
            return success(response.getBody());
        } catch (Exception e) {
            Map<String, Object> result = new HashMap<>();
            result.put("message", "重新生成完成（模拟）");
            return success(result);
        }
    }
}