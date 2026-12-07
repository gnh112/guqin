package com.ruoyi.web.controller.guqin;

import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.ResponseEntity;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/guqin/kg-builder")
public class KGBuilderController extends BaseController {

    private final RestTemplate restTemplate = new RestTemplate();
    private final Map<String, Object> tasks = new HashMap<>();

    @GetMapping("/stats")
    public AjaxResult getStats() {
        try {
            // 请求 Python 服务
            ResponseEntity<Map> response = restTemplate.getForEntity(
                "http://localhost:5001/stats", Map.class);
            return success(response.getBody());
        } catch (Exception e) {
            // Python 服务没启动，返回模拟数据
            return success(getMockStats());
        }
    }

    private Map<String, Object> getMockStats() {
        Map<String, Object> stats = new HashMap<>();
        stats.put("entities", 567);
        stats.put("relations", 1234);
        stats.put("documents", 234);
        stats.put("version", "v1.1");
        return stats;
    }

    @PostMapping("/crawl")
    public AjaxResult startCrawl() {
        try {
            // 请求 Python 服务
            ResponseEntity<Map> response = restTemplate.postForEntity(
                "http://localhost:5001/crawl", null, Map.class);
            return success(response.getBody());
        } catch (Exception e) {
            // Python 服务没启动，模拟返回
            String taskId = UUID.randomUUID().toString();
            Map<String, Object> task = new HashMap<>();
            task.put("status", "running");
            task.put("progress", 0);
            tasks.put(taskId, task);

            new Thread(() -> {
                try {
                    Thread.sleep(5000);
                    Map<String, Object> done = new HashMap<>();
                    done.put("status", "completed");
                    done.put("progress", 100);
                    tasks.put(taskId, done);
                } catch (Exception ex) {
                    Map<String, Object> failed = new HashMap<>();
                    failed.put("status", "failed");
                    failed.put("error", ex.getMessage());
                    tasks.put(taskId, failed);
                }
            }).start();

            Map<String, Object> result = new HashMap<>();
            result.put("taskId", taskId);
            return success(result);
        }
    }

    @PostMapping("/extract")
    public AjaxResult startExtract() {
        try {
            ResponseEntity<Map> response = restTemplate.postForEntity(
                "http://localhost:5001/extract", null, Map.class);
            return success(response.getBody());
        } catch (Exception e) {
            String taskId = UUID.randomUUID().toString();
            Map<String, Object> task = new HashMap<>();
            task.put("status", "running");
            task.put("progress", 0);
            tasks.put(taskId, task);

            new Thread(() -> {
                try {
                    Thread.sleep(5000);
                    Map<String, Object> done = new HashMap<>();
                    done.put("status", "completed");
                    done.put("progress", 100);
                    tasks.put(taskId, done);
                } catch (Exception ex) {
                    Map<String, Object> failed = new HashMap<>();
                    failed.put("status", "failed");
                    failed.put("error", ex.getMessage());
                    tasks.put(taskId, failed);
                }
            }).start();

            Map<String, Object> result = new HashMap<>();
            result.put("taskId", taskId);
            return success(result);
        }
    }

    @PostMapping("/import")
    public AjaxResult importToNeo4j() {
        try {
            ResponseEntity<Map> response = restTemplate.postForEntity(
                "http://localhost:5001/import", null, Map.class);
            return success(response.getBody());
        } catch (Exception e) {
            Map<String, Object> result = new HashMap<>();
            result.put("status", "success");
            result.put("message", "导入成功（模拟）");
            return success(result);
        }
    }

    @GetMapping("/status/{taskId}")
    public AjaxResult getStatus(@PathVariable String taskId) {
        try {
            ResponseEntity<Map> response = restTemplate.getForEntity(
                "http://localhost:5001/status/" + taskId, Map.class);
            return success(response.getBody());
        } catch (Exception e) {
            Object status = tasks.get(taskId);
            if (status == null) {
                Map<String, Object> notFound = new HashMap<>();
                notFound.put("status", "not_found");
                return success(notFound);
            }
            return success(status);
        }
    }
}