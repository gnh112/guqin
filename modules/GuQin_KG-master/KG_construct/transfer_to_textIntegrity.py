import json
import os

# 定义需要过滤的关键词（标题中包含这些内容的 section 或 subsection 将被忽略）
def is_relevant_title(title):
    junk_keywords = [
        "外部链接", "延伸阅读", "引用", "参考书籍", "参考书目", "参考来源", "资料来源",
        "参考", "相关记录", "相关条目", "备注", "参考文献", "参考资料", "外部资料", "外部链接",
        "延伸阅读", "外部连接", "注释", "参见"
    ]
    for keyword in junk_keywords:
        if keyword in title:
            return False
    return True


def filter_sections(sections):
    filtered_sections = []
    for section in sections:
        # 如果 section 的标题不符合要求，则跳过
        if not is_relevant_title(section.get("title", "")):
            continue
        # 对 subsection 进行同样过滤
        if "subsections" in section and section["subsections"]:
            section["subsections"] = [
                sub for sub in section["subsections"]
                if is_relevant_title(sub.get("title", ""))
            ]
        filtered_sections.append(section)
    return filtered_sections


def format_content(content_list):
    # 对content中的每个对象去除换行符，并且每个对象单独换行输出
    return "\n".join(item.replace("\n", "") for item in content_list)


def split_into_blocks(data):
    blocks = []
    # 构造全局信息：核心词和简介（假设简介存储在 "intros" 中，取第一项）
    global_info = f"【核心词】{data.get('key', '')}\n"
    intros = data.get("intros", [])
    if intros:
        global_info += "【简介】\n"+format_content(intros)

    # Block 1：仅包含全局信息
    blocks.append(global_info.strip())

    # 每个 section 作为一个块，如果有 content 则输出
    for section in data.get("sections", []):
        if section.get("content"):
            block = f"## 【标题层级】{section.get('title', '')}\n" \
                    + "【内容】\n" + format_content(section.get("content", []))
            blocks.append(block.strip())
        # 每个 subsection作为独立块
        for sub in section.get("subsections", []):
            block = f"## 【标题层级】{section.get('title', '')} → {sub.get('title', '')}\n" \
                    + "【内容】\n" + format_content(sub.get("content", []))
            blocks.append(block.strip())
    return blocks


def process_file(input_file, output_root_folder):
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # 过滤掉不需要的 sections
    data["sections"] = filter_sections(data.get("sections", []))
    # 将数据拆分为多个块
    blocks = split_into_blocks(data)

    base_filename = os.path.splitext(os.path.basename(input_file))[0]
    # 创建以 JSON 文件名命名的子文件夹

    # 将所有块合并到一个文件中
    output_file = os.path.join(output_root_folder, f"{base_filename}.txt")
    with open(output_file, 'w', encoding='utf-8') as f_out:
        f_out.write("\n\n".join(blocks))
    print(f"Processed: {base_filename} -> 1 file saved in {output_file}")


# 设置输入和输出文件夹路径
input_directory = "../Data/jsons_thirdVersion"     # 你的 JSON 文件目录
output_directory = "../Data/textsIntegrity"     # 输出目录
os.makedirs(output_directory, exist_ok=True)

# 批量处理目录下所有 JSON 文件，每个 JSON 文件的转换结果保存在一个独立的子文件夹中
for filename in os.listdir(input_directory):
    if filename.endswith(".json"):
        input_path = os.path.join(input_directory, filename)
        process_file(input_path, output_directory)