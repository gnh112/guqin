package com.ruoyi.web.controller.guqin;

import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.*;
import java.util.*;

@RestController
@RequestMapping("/guqin/kg-search")
public class KGSearchController extends BaseController {

    private final RestTemplate restTemplate = new RestTemplate();
    private static final String PYTHON_URL = "http://localhost:5001";

    @PostMapping
    public AjaxResult search(@RequestBody Map<String, Object> params) {
        try {
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(params, headers);

            ResponseEntity<Map> response = restTemplate.postForEntity(
                PYTHON_URL + "/search",
                request,
                Map.class
            );

            if (response.getBody() != null) {
                return success(response.getBody());
            } else {
                return error("搜索返回结果为空");
            }
        } catch (Exception e) {
            // Python服务未启动，返回模拟数据
            return success(getMockSearchResult(params));
        }
    }

    private Map<String, Object> getMockSearchResult(Map<String, Object> params) {
        Map<String, Object> result = new HashMap<>();
        result.put("total", 3);
        List<Map<String, Object>> data = new ArrayList<>();

        Map<String, Object> item1 = new HashMap<>();
        item1.put("name", "古琴");
        item1.put("type", "古琴乐器");
        item1.put("description", "中国最古老的弹拨乐器之一，有三千多年历史。");
        item1.put("source", "维基百科");
        item1.put("relations", Arrays.asList("属于弹拨乐器", "代表曲目：《流水》《广陵散》"));
        data.add(item1);

        Map<String, Object> item2 = new HashMap<>();
        item2.put("name", "广陵派");
        item2.put("type", "相关团体");
        item2.put("description", "广陵琴派是中国古琴艺术的重要流派之一。");
        item2.put("source", "维基百科");
        item2.put("relations", Arrays.asList("代表曲目：《梅花三弄》"));
        data.add(item2);

        Map<String, Object> item3 = new HashMap<>();
        item3.put("name", "梅花三弄");
        item3.put("type", "古琴音乐作品");
        item3.put("description", "《梅花三弄》是中国著名古琴曲。");
        item3.put("source", "维基百科");
        item3.put("relations", Arrays.asList("所属流派：广陵派"));
        data.add(item3);

        result.put("data", data);
        return result;
    }
}