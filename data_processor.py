import re
import json
import os

BASE_DIR = r"c:\DiskD\Projects\sora-no-kiseki-1st"
RAW_DATA_DIR = os.path.join(BASE_DIR, "raw_data")
OUTPUT_FILE = os.path.join(BASE_DIR, "data.json")

def parse_markdown_table(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    headers = []
    data = []
    
    for line in lines:
        line = line.strip()
        if not line.startswith('|'):
            continue
        
        # Split by pipe and remove empty strings from leading/trailing pipes
        parts = [p.strip() for p in line.split('|')]
        parts = parts[1:-1] # Remove first and last empty elements from split
        
        if not headers:
            headers = parts
        elif '---' in parts[0]:
            continue
        else:
            row = {}
            for i, part in enumerate(parts):
                if i < len(headers):
                    row[headers[i]] = part
            data.append(row)
    return data

def parse_elemental_values(value_str):
    """
    Parses strings like "地×1", "地×3、风×3" into a dictionary {"Earth": 1}
    Also handles "全" (All) conversions if necessary, but here we stick to raw parsing.
    The mapping from Chinese char to key will be consolidated.
    """
    if not value_str or value_str == '—':
        return {}
    
    elements_map = {
        '地': 'Earth', '水': 'Water', '火': 'Fire', '风': 'Wind', 
        '时': 'Time', '空': 'Space', '幻': 'Mirage'
    }
    
    result = {}
    
    # Use finditer to catch ALL occurrences in the string, regardless of separators
    matches = re.finditer(r'([地水火风时空幻])(?:×?)(\d+)', value_str)
    
    for match in matches:
        elem_char, val = match.groups()
        elem_key = elements_map.get(elem_char)
        if elem_key:
            # If element already exists (unlikely in this format but good to be safe), add to it? 
            # Or just set it. Usually they are unique.
            result[elem_key] = int(val)
            
    return result

def parse_slot_restriction(slot_val):
    elements_map = {
        '地': 'Earth', '水': 'Water', '火': 'Fire', '风': 'Wind', 
        '时': 'Time', '空': 'Space', '幻': 'Mirage',
        '全': 'All' # 'All' means no restriction usually, or restricted to any? 
                   # In chars table, '全' usually means open slot. 
                   # Specific element means restricted to that element.
    }
    return elements_map.get(slot_val, 'None') # None or specific element

def process_characters():
    raw = parse_markdown_table(os.path.join(RAW_DATA_DIR, "characters_raw.md"))
    characters = {}
    
    for row in raw:
        name = row['人物']
        line_id = int(row['Line'])
        
        if name not in characters:
            characters[name] = {'name': name, 'lines': {}}
            
        slots = []
        # Check Slot 1 to Slot 5
        for i in range(1, 6):
            key = f'Slot {i}'
            if key in row and row[key]:
                slots.append(parse_slot_restriction(row[key]))
        
        characters[name]['lines'][line_id] = slots
        
    return characters

def process_orbments():
    raw = parse_markdown_table(os.path.join(RAW_DATA_DIR, "orbments_raw.md"))
    orbments = {}
    
    for row in raw:
        name = row['名称']
        element_str = row['属性'] # The main element of the orbment (for color/restriction check)
        values_str = row['属性值'] # The provided values
        
        elements_map = {
            '地': 'Earth', '水': 'Water', '火': 'Fire', '风': 'Wind', 
            '时': 'Time', '空': 'Space', '幻': 'Mirage'
        }
        main_element = elements_map.get(element_str, 'Unknown')
        
        attributes = parse_elemental_values(values_str)
        
        orbments[name] = {
            'name': name,
            'element': main_element,
            'attributes': attributes,
            'effect': row['效果']
        }
    return orbments

def process_arts():
    raw = parse_markdown_table(os.path.join(RAW_DATA_DIR, "arts_raw.md"))
    arts = []
    
    for row in raw:
        name = row['技能名称']
        req_str = row['学习条件']
        
        # Learning conditions look like "地1", "地3风2"
        # My parse function handles "地×1" well, let's adjust it to handle "地1" too.
        # Adjusted parse_elemental_values regex to (?:×?)
        
        requirements = parse_elemental_values(req_str)
        
        arts.append({
            'name': name,
            'element': row['属性'], # Chinese character
            'type': row['类型细分'],
            'requirements': requirements,
            'power': row.get('威力', ''),
            'desc': row.get('效果（支援技能在超能驱动状态时发动概率为100%，括弧内为常态时发动概率）', '')
        })
    return arts

def main():
    data = {
        'characters': process_characters(),
        'orbments': process_orbments(),
        'arts': process_arts()
    }
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    
    print(f"Data generated at {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
