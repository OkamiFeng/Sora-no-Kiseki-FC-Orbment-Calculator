import json
import os
from typing import List, Dict, Set, Any

DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data.json")

class OrbmentCalculator:
    def __init__(self):
        self.data = self._load_data()
        self.characters = self.data['characters']
        self.orbments = self.data['orbments']
        self.arts = self.data['arts']

    def _load_data(self):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

    def get_characters(self) -> Dict:
        return self.characters

    def get_orbments(self) -> Dict:
        return self.orbments
        
    def get_arts(self) -> List:
        return self.arts

    def calculate_arts(self, character_name: str, slots_config: Dict[str, str]) -> List[Dict]:
        """
        Calculates arts based on character and orbment configuration.
        
        Args:
            character_name: Name of the character (e.g., "エステル")
            slots_config: Dictionary mapping 'line_id-slot_index' to 'orbment_name'.
                          Example: {'0-0': '防御１', '1-0': '攻击１'}
        
        Returns:
            List of Art objects that are activated.
        """
        if character_name not in self.characters:
            return []

        char_data = self.characters[character_name]
        lines_data = char_data['lines']
        
        # 1. Calculate base attributes for each Line (from orbments placed on that line directly)
        line_attributes = {} # line_id -> {Element: Value}
        
        # Initialize attributes for all lines present in character data
        for line_id in lines_data:
            line_attributes[int(line_id)] = {}

        # Fill in attributes from configuration
        for slot_key, orb_name in slots_config.items():
            if not orb_name:
                continue
            
            # Parse key "line_id-slot_index"
            try:
                line_id_str, slot_idx_str = slot_key.split('-')
                line_id = int(line_id_str)
            except ValueError:
                continue
                
            orb = self.orbments.get(orb_name)
            if not orb:
                continue
                
            # Add orbment attributes to the line
            current_attrs = line_attributes.get(line_id, {})
            for elem, val in orb['attributes'].items():
                current_attrs[elem] = current_attrs.get(elem, 0) + val
            line_attributes[line_id] = current_attrs

        # 2. Apply Line 0 inheritance
        # Line 0 attributes are added to all OTHER lines.
        line0_attrs = line_attributes.get(0, {})
        
        final_line_attributes = {}
        
        for line_id, attrs in line_attributes.items():
            if line_id == 0:
                final_line_attributes[0] = attrs.copy()
            else:
                # Merge Line 0 into Line N
                merged = attrs.copy()
                for elem, val in line0_attrs.items():
                    merged[elem] = merged.get(elem, 0) + val
                final_line_attributes[line_id] = merged

        # 3. Check Arts requirements
        activated_arts_map = {} # name -> {art_data, lines: []}
        
        # Sort lines to ensure deterministic order (0, 1, 2...)
        sorted_line_ids = sorted(final_line_attributes.keys())

        for line_id in sorted_line_ids:
            # Skip Line 0 (Central Slot) for Art calculation as it's inherited by other lines
            if line_id == 0:
                continue

            total_attrs = final_line_attributes[line_id]
            for art in self.arts:
                if self._check_requirements(art['requirements'], total_attrs):
                    if art['name'] not in activated_arts_map:
                        art_copy = art.copy()
                        art_copy['source_lines'] = []
                        activated_arts_map[art['name']] = art_copy
                    
                    if line_id not in activated_arts_map[art['name']]['source_lines']:
                        activated_arts_map[art['name']]['source_lines'].append(line_id)

        return list(activated_arts_map.values())

    def get_effective_attributes(self, character_name: str, slots_config: Dict[str, str]) -> Dict[int, Dict[str, int]]:
        """
        Returns the effective attributes for each line (including Line 0 inheritance).
        """
        if character_name not in self.characters:
            return {}

        char_data = self.characters[character_name]
        lines_data = char_data['lines']
        
        line_attributes = {} 
        for line_id in lines_data:
            line_attributes[int(line_id)] = {}

        for slot_key, orb_name in slots_config.items():
            if not orb_name: continue
            try:
                line_id_str, slot_idx_str = slot_key.split('-')
                line_id = int(line_id_str)
            except ValueError: continue
                
            orb = self.orbments.get(orb_name)
            if not orb: continue
            
            current_attrs = line_attributes.get(line_id, {})
            for elem, val in orb['attributes'].items():
                current_attrs[elem] = current_attrs.get(elem, 0) + val
            line_attributes[line_id] = current_attrs

        line0_attrs = line_attributes.get(0, {})
        final_line_attributes = {}
        
        for line_id, attrs in line_attributes.items():
            if line_id == 0:
                final_line_attributes[0] = attrs.copy()
            else:
                merged = attrs.copy()
                for elem, val in line0_attrs.items():
                    merged[elem] = merged.get(elem, 0) + val
                final_line_attributes[line_id] = merged
                
        return final_line_attributes



    def _check_requirements(self, requirements: Dict[str, int], attributes: Dict[str, int]) -> bool:
        """
        Check if attributes satisfy requirements.
        """
        for elem, req_val in requirements.items():
            if attributes.get(elem, 0) < req_val:
                return False
        return True

    def validate_slot(self, character_name: str, line_id: int, slot_index: int, orbment_name: str, current_config: Dict[str, str] = {}) -> bool:
        """
        Checks if an orbment can be placed in a specific slot.
        Enforces unique orbment constraint per character.
        """
        if character_name not in self.characters:
            return False
            
        char_lines = self.characters[character_name]['lines']
        line_key = str(line_id)
        if line_key not in char_lines:
            return False
            
        slots = char_lines[line_key]
        if slot_index < 0 or slot_index >= len(slots):
            return False
            
        restriction = slots[slot_index]
        orb = self.orbments.get(orbment_name)
        if not orb:
            return False # Invalid orbment name
            
        # 1. Check uniqueness constraint
        # Check if orbment_name is already in current_config (excluding the slot we are trying to fill)
        current_slot_key = f"{line_id}-{slot_index}"
        for key, name in current_config.items():
            if key != current_slot_key and name == orbment_name:
                return False # Already equipped elsewhere

        if restriction == 'All':
            return True
        
        if orb['element'] == restriction:
            return True
            
        return False
