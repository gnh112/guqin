from bs4 import BeautifulSoup
import json
import requests
import re
import csv
import time
import pandas as pd
def read_candidates(known_csv_file):
    names = []
    hrefs = []
    try:
        with open(known_csv_file, mode='r', newline='', encoding='utf-8') as file:
            reader = csv.reader(file)
            for row in reader:
                if row:
                    names.append(row[0])
                    hrefs.append(row[1])
    except FileNotFoundError:
        # 如果文件不存在，返回空集
        return names,hrefs
    return names,hrefs
def get_html(url):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0',
               'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7'  # 指定简体中文
               }
    ##这里要设置代理
    proxy = {
        ##########http
        ##########https
    }
    response = requests.get(url, headers=headers, proxies=proxy)
    response.encoding = 'utf-8'  # 设置编码
    return response.text
def parse_page(name,url,html_content):
    soup = BeautifulSoup(html_content, "lxml")
    target_div = soup.find("div", {"class": "mw-content-ltr mw-parser-output"})
    # 存储小标题和内容的结构
    sections = []
    current_section = None
    current_subsection = None
    pattern = r"\[\d+\]"
    intros = []
    intro_flag = 0
    # 遍历目标 div 的所有子节点
    junk_txt = ['[',']','[编辑]','编辑']
    skip_element = ['a','style','table']
    skip_class = ['side-box','navbox-styles','navbox','link']
    # '''直接保存表格，排除不需要的表格格式'''
    # exclude_class = ['box-Refimprove', 'nowraplinks']
    # filtered_tables = []
    # tables = soup.find_all('table')
    # for table in tables:
    #     table_classes = table.get('class', [])
    #     if not any(cls in table_classes for cls in exclude_class):
    #         filtered_tables.append(table)
    # for i, table in enumerate(filtered_tables,start=1):
    #     try:
    #         # 使用pandas读取表格数据
    #         df = pd.read_html(str(table))[0]
    #         file_path_csv = '../Data/Tables/' + name + f'_{i}.csv'
    #         file_path_txt = '../Data/Tables/' + name + f'_{i}.txt'
    #         # 保存为CSV文件，保留表格结构
    #         df.to_csv(file_path_csv, index=False, encoding='utf-8-sig')
    #         print(f"table已成功保存为{file_path_csv}")
    #         with open(file_path_txt, 'w', encoding='utf-8') as file:
    #             file.write(url)
    #     except Exception as e:
    #         print(f"解析表格 {i} 失败: {e}")
    #         continue
    infobox = soup.find('table', class_='infobox')
    knowledge = {}
    if infobox:
        for row in infobox.find_all('tr'):
            th = row.find('th')  # 属性名
            td = row.find('td')  # 属性值
            if not th or not td:
                continue  # 如果当前行没有属性名或属性值，则跳过
            th_text = th.get_text(strip=True)  # 提取属性名
            td_text = '\t'.join([tdi.get_text(strip=True) for tdi in row.find_all('td')])  # 提取所有 td 并用 \t 连接
            if th_text and td_text:  # 确保都不为空
                knowledge[th_text] = re.sub(r'\s', '', td_text)  # 去掉空格
        if knowledge:
            file_infotable_path = '../Data/InfoTables/' + name + f'.txt'
            with open(file_infotable_path, 'w', encoding='utf-8') as file:
                file.write(str(knowledge))
    filtered_tables = []
    tables = soup.find_all('table')
    for table in tables:
        table_classes = table.get('class', [])
        if 'wikitable' in table_classes:
            filtered_tables.append(table)
    for i, table in enumerate(filtered_tables,start=1):
        try:
            # 使用pandas读取表格数据
            df = pd.read_html(str(table))[0]
            file_path_csv = '../Data/WikiTables/' + name + f'_{i}.csv'
            # 保存为CSV文件，保留表格结构
            df.to_csv(file_path_csv, index=False, encoding='utf-8-sig')
            print(f"table已成功保存为{file_path_csv}")
        except Exception as e:
            print(f"解析表格 {i} 失败: {e}")
            continue
    for element in target_div.find_all(recursive=False):
        # print("element: ")
        # print(element)
        if any(item in element.get("class",[]) for item in skip_class):
            continue
        if not intro_flag and element.name == 'p':
            intro = re.sub(pattern, '', element.get_text(strip=True))
            intros.append(intro)
        if "mw-heading2" in element.get("class", []):
            intro_flag = 1
            # 遇到 mw-heading2，开始一个新的主标题
            # if element.get_text(strip=True) in skip_data:
            #     break
            if current_section:
                if current_subsection:
                    current_section["subsections"].append(current_subsection)  # 保存上一小小标题
                sections.append(current_section)  # 保存上一个小标题
            current_section = {
                "title": re.sub(pattern,'',element.get_text(strip=True).replace('[编辑]','')),
                "content": [],
                "subsections": []
            }
            current_subsection = None
        elif "mw-heading3" in element.get("class", []) and current_section:
            # 遇到 mw-heading3，开始一个新的小小标题
            if current_subsection:
                current_section["subsections"].append(current_subsection)  # 保存上一小小标题
            current_subsection = {
                "title": re.sub(pattern,'',element.get_text(strip=True).replace('[编辑]','')),
                "content": []
            }
        else:
            if element.name not in skip_element:
                text = re.sub(pattern,'',element.get_text(strip=True))
                if text and text not in junk_txt:
                    if current_subsection:
                        current_subsection["content"].append(text)
                    elif current_section:
                        current_section["content"].append(text)
        # elif element.name == "ul" or element.name == "ol":
        #     # 如果是 ul 或 ol，提取其中的 li 内容
        #     li_items = [re.sub(pattern,'',li.get_text(strip=True)) for li in element.find_all("li")]
        #     if current_subsection:
        #         current_subsection["content"].extend(li_items)
        #     elif current_section:
        #         current_section["content"].extend(li_items)
        # elif element.name == "p":
        #     # 如果是 p 标签，直接保存内容
        #     p_text = re.sub(pattern,'',element.get_text(strip=True))
        #     if current_subsection:
        #         current_subsection["content"].append(p_text)
        #     elif current_section:
        #         current_section["content"].append(p_text)

    # 保存最后一个小小标题和小标题
    if current_subsection and current_section:
        current_section["subsections"].append(current_subsection)
    if current_section:
        sections.append(current_section)
    return intros,sections
def save_json(key,intros,sections,filename):
    # 构造结果
    result = {
        "key": key,
        "intros": intros,
        "sections": sections
    }
    # 保存为 JSON 文件
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=4)
    print(f"json数据已成功保存到{filename}")
def start():
    num=0
    file_path = '../Data/links_data.csv'
    names,hrefs = read_candidates(file_path)
    for name,href in zip(names,hrefs):
        num+=1
        # if num<=69:
        #     continue
        html_content = get_html(href)
        intro, sections = parse_page(name,href,html_content)
        file_name = '../Data/jsons_thirdVersion/'+f'{num}'+name+".json"
        save_json(name,intro, sections, file_name)
        time.sleep(2)
if __name__ == '__main__':
    start()



