from typing import List, Dict, Optional
from backend.logic import OrbmentCalculator
import itertools

class OrbmentSolver:
    def __init__(self, calculator: OrbmentCalculator):
        self.calc = calculator
        self.orbments = list(calculator.get_orbments().values())
        # Filter out "high tier" orbments if needed? Or try all?
        # Optimization: Sort orbments by value density?
        
    def suggest_setup(self, character_name: str, desired_arts: List[str]) -> Dict[str, str]:
        """
        Finds a configuration that provides the desired arts.
        Returns a dict of slot_key -> orbment_name.
        Returns None if no solution found.
        """
        # 1. Get Arts requirements
        required_arts_data = [art for art in self.calc.get_arts() if art['name'] in desired_arts]
        if not required_arts_data:
            return {}

        # Group requirements?
        # Problem: We don't know which line needs to satisfy which art.
        # Heuristic: Try to fit ALL arts on the "Longest Line" + Line 0 first.
        # If that fails, try distributing?
        # Actually, in FC, usually you build one "Caster" line.
        # Strategy:
        # 1. Identify valid lines for the character.
        # 2. Try to satisfy ALL requirements on the single "best" line (max slots).
        
        char_data = self.calc.get_characters()[character_name]
        lines = char_data['lines']
        
        # Find longest line (excluding Line 0, but counting L0 slots in logic implies L0 is shared)
        # In my logic, L1 includes L0. So L1 length = L1_slots + L0_slots.
        # We need to find the specific Line ID that has the most slots.
        
        best_line_id = 1
        max_slots = 0
        for lid in lines:
            if lid == "0": continue
            count = len(lines[lid])
            if count > max_slots:
                max_slots = count
                best_line_id = int(lid)
        
        # Target: Satisfy total element requirements for the set of arts on (L0 + BestLine).
        # Calculate max requirement for each element
        final_reqs = {}
        for art in required_arts_data:
            for elem, val in art['requirements'].items():
                final_reqs[elem] = max(final_reqs.get(elem, 0), val)
        
        # Now we need to fill Line 0 sites + BestLine sites to meet final_reqs.
        l0_slots = len(lines["0"])
        target_slots = len(lines[str(best_line_id)])
        
        # Slots to fill:
        # L0 slots: indices 0 to l0_slots-1. keys: "0-0", ...
        # L1 slots: indices 0 to target_slots-1. keys: f"{best_line_id}-0", ...
        
        available_slots = []
        for i in range(l0_slots):
            available_slots.append({"key": f"0-{i}", "restriction": lines["0"][i]})
        for i in range(target_slots):
            available_slots.append({"key": f"{best_line_id}-{i}", "restriction": lines[str(best_line_id)][i]})
            
        # Backtracking Search
        # optimize: Try high-value quartz first.
        # Filter orbments: If we need Time, prioritize Time quartz.
        
        solution = self._solve_recursive(final_reqs, {}, available_slots, 0)
        return solution

    def _solve_recursive(self, pending_reqs, current_config, slots, slot_idx):
        # Check if satisfied
        if self._is_satisfied(pending_reqs, current_config):
           return current_config

        if slot_idx >= len(slots):
            return None
            
        slot = slots[slot_idx]
        slot_key = slot['key']
        restriction = slot['restriction']
        
        # Pruning: If current config values + max possible remaining values < reqs?
        
        # Try putting an orbment here
        # Optimization: Only try orbments relevant to pending_reqs?
        # Or always try "Empty" (skip) first?
        # Better: Try "Action 1" etc.
        
        # We need a reduced list of candidates.
        candidates = self._get_candidates(restriction, pending_reqs)
        
        for orb_name in candidates:
            # Add to config
            new_config = current_config.copy()
            new_config[slot_key] = orb_name
            
            # Recurse
            res = self._solve_recursive(pending_reqs, new_config, slots, slot_idx + 1)
            if res:
                return res
        
        # Also try leaving empty if needed? (Usually better to fill if possible, but maybe we need space?)
        # But for "getting arts", filling is always >= empty.
        # Unless we run out of orbments? (Unique quartz?)
        # For this generic solver, assume infinite shop or limited unique?
        # Let's assume infinite basic quartz, but unique rare ones?
        # data.json doesn't specify unique. Assume infinite for now.
        
        # Try skipping this slot (empty)
        # res = self._solve_recursive(pending_reqs, current_config, slots, slot_idx + 1)
        # if res: return res
        
        return None

    def _get_candidates(self, restriction, pending_reqs):
        # Return list of orbment names.
        # Filter by restriction.
        # Sort by usefulness towards pending_reqs.
        
        cands = []
        for orb in self.orbments:
            # Restriction check
            if restriction != 'All' and orb['element'] != restriction:
                continue
            
            # Usefulness check: Does this orbment provide ANY attribute we currently need?
            # calc "needed" = pending_reqs - current_attrs.
            # But here `pending_reqs` is constant target.
            
            # Actually, `_is_satisfied` recalculates total.
            # Here we just want candidates.
            # Just return all valid for slot? Too many (~100).
            # Filter: only return if it gives attributes in pending_reqs keys?
            
            provides_useful = False
            for attr in orb['attributes']:
                if attr in pending_reqs: # Simplified check
                    provides_useful = True
                    break
            
            # If we strictly need Earth, picking Water is waste?
            # Unless we have free slots.
            
            if provides_useful:
                cands.append(orb)
                
        # Sort candidates by total attribute value desc?
        cands.sort(key=lambda x: sum(x['attributes'].values()), reverse=True)
        return [o['name'] for o in cands]

    def _is_satisfied(self, target_reqs, config):
        # Calculate current sums
        current_sums = {}
        for orb_name in config.values():
            orb = self.calc.orbments.get(orb_name)
            for k, v in orb['attributes'].items():
                current_sums[k] = current_sums.get(k, 0) + v
        
        for k, v in target_reqs.items():
            if current_sums.get(k, 0) < v:
                return False
        return True
