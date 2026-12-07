import re

import requests
import json
import os
url = "https://api.siliconflow.cn/v1/chat/completions"
#输入文件的文件夹
input_folder = ''
#输出文件的文件夹
output_folder = ''
#提示词路径
prompt_path = ''
with open(prompt_path, "r", encoding="utf-8") as file1:
    prompt = file1.read()
def process(prompt,input_content):
    payload = {
        "model": "Pro/deepseek-ai/DeepSeek-R1",
        "stream": False,
        "max_tokens": 8192,
        "temperature": 0.6,
        "top_p": 0.95,
        "top_k": 100,
        "frequency_penalty": 0,
        "n": 1,
        "messages": [
            {
                "content": prompt,
                "role": "system"
            },
            {
                "content": input_content,
                "role": "user"
            }
        ],
        "response_format": {"type": "text"}
    }
    headers = {
        "Authorization": "Bearer ##############",   ##设置密钥
        "Content-Type": "application/json"
    }
    response = requests.request("POST", url, json=payload, headers=headers)
    return json.loads(response.text)
def start(source_folder, target_folder):
    # 确保目标文件夹存在，如果不存在则创建
    if not os.path.exists(target_folder):
        os.makedirs(target_folder)
    # 遍历源文件夹中的所有文件
    for filename in os.listdir(source_folder):
        # 检查文件是否是txt文件
        if filename.endswith('.txt'):
            # 构建源文件和目标文件的完整路径
            try:
                source_file = os.path.join(source_folder, filename)
                target_file = os.path.join(target_folder, filename)
                if os.path.exists(target_file):
                    continue
                with open(source_file,"r",encoding="utf-8") as file_read, \
                        open(target_file,"w",encoding="utf-8") as file_write:
                    input_content = file_read.read()
                    output_content = process(prompt,input_content)["choices"][0]["message"]["content"]
                    file_write.write(output_content)
                    print(f"{target_file}----Done.")
            except Exception as e:
                print(e)
                print(f'{source_file}------------------失败了')
                continue
            # break
if __name__ == '__main__':
    start(input_folder,output_folder)