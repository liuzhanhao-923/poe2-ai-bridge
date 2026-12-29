"""Read-only helpers. No arbitrary path or URL exposed to MCP."""
from xml.etree import ElementTree as ET
from samples import encode
from math import isfinite


def register(mcp, unpack, active, groups, item_text, prepare):
    def describe(root):
        items = root.find("Items")
        gear = {}
        slots = active(root,"Item","activeItemSet")
        if items is not None:
            by_id = {item.get("id"): item for item in items.findall("Item")}
            for slot in active(root,"Item","activeItemSet"):
                name, iid = slot.get("name"), slot.get("itemId")
                if slot.tag != "Slot" or not name or iid in (None,"0",""): continue
                gear[name] = item_text(by_id[iid]) if iid in by_id else "[missing item]"
        tree = root.find("Tree")
        trees = tree.findall("Spec") if tree is not None else []
        spec = int(tree.get("activeSpec","1")) if trees else 0
        if trees and not 1 <= spec <= len(trees):
            raise ValueError("Invalid active Spec index")
        def nodes(el):
            return sorted(set(el.get("nodes","").split(","))-{""}) if el is not None else []
        build = root.find("Build")
        return {
            "character": {k:build.get(k) for k in ("className","ascendClassName","level","mainSocketGroup")},
            "weaponSet": ((slots.get("weaponSet") if items is not None else None)
                          or (items.get("weaponSet","1") if items is not None else "unknown")),
            "gear":gear,
            "skills":[{"group":i,"slot":s.get("slot"),"enabled":s.get("enabled","true"),
                       "set1":s.get("set1"),"set2":s.get("set2"),
                       "gems":[{k:g.get(k) for k in ("nameSpec","level","quality","enabled")} for g in s.findall("Gem")]}
                      for i,s in enumerate(groups(root),1)],
            "trees":[{"active":i==spec,"version":x.get("treeVersion"),"all":nodes(x),
                      "set1":nodes(x.find("WeaponSet1")),"set2":nodes(x.find("WeaponSet2")),
                      "jewels":{s.get("nodeId"): item_text(by_id[s.get("itemId")]) if items is not None and s.get("itemId") in by_id else "[empty or missing]" for s in x.findall("Sockets/Socket") if s.get("nodeId")}} for i,x in enumerate(trees,1)],
            "conditions":[{k:x.get(k) for k in ("name","boolean","number","string") if x.get(k) is not None}
                          for x in root.findall(".//Config//Input") if x.get("name")!="customMods"]
        }

    @mcp.tool()
    def build_audit(code:str, second_code:str="")->dict:
        """Only explicit user-provided public links go online. Active equipment, tree IDs, jewel sockets, weapon sets, skills and config inputs. With B, show changed sections. Not legality validation. Omitted data includes custom mods."""
        a = describe(unpack(code))
        if not second_code: return a
        b = a if code == second_code else describe(unpack(second_code))
        delta = {}
        for k in a:
            if a[k] == b[k]: continue
            if k=="gear":
                delta[k]={slot:{"before":a[k].get(slot),"after":b[k].get(slot)} for slot in sorted(set(a[k])|set(b[k])) if a[k].get(slot)!=b[k].get(slot)}
            else: delta[k]={"before":a[k],"after":b[k]}
        return {"changes":delta,"scope":"Selected fields only. Verify custom mods and item legality separately."}

    @mcp.tool()
    def gem_variant(code:str, group:int, gem:int, level:int)->dict:
        """Only user-supplied public links go online. Change exactly one existing gem level in a copy. Group and gem indices start at 1. Verify legal levels and requirements before using."""
        root=unpack(code)
        skills=groups(root)
        if not 1<=group<=len(skills): raise ValueError("Unknown group")
        gems=skills[group-1].findall("Gem")
        if not 1<=gem<=len(gems) or not 1<=level<=21: raise ValueError("Check gem index or level 1..21")
        target=gems[gem-1]
        before=target.get("level")
        target.set("level",str(level))
        return {"name":target.get("nameSpec"),"before":before,"after":level,"pob_code":encode(root)}

    @mcp.tool()
    def pob4agents_check(code:str)->dict:
        """Optional. Only explicit user-provided public links go online. Inspect a sanitized PoB2 build using the locally installed pob4agents CLI."""
        from pob_adapter import inspect_pob4agents
        return inspect_pob4agents(ET.tostring(prepare(unpack(code),""),encoding="unicode"))

    @mcp.tool()
    def damage_budget(hits:list[float], counts:list[float], seconds:float, costs:list[float]|None=None)->dict:
        """Offline toy rate calculation. Use measured effective hit counts including overlap. Costs, if present, are total mana spent per source over the window. No automatic proc prediction."""
        if not hits or len(hits)>64 or len(hits)!=len(counts) or seconds<=0 or (costs is not None and len(costs)!=len(hits)):
            raise ValueError("Provide equal-size lists and positive seconds")
        if not all(isfinite(v) and v>=0 for v in [seconds,*hits,*counts,*(costs or [])]):
            raise ValueError("Use finite non-negative numbers")
        parts=[a*b/seconds for a,b in zip(hits,counts)]
        if not isfinite(sum(parts)): raise ValueError("Rates too large")
        return {"per_second":parts,"total_per_second":sum(parts),"mana_per_second":None if costs is None else sum(costs)/seconds,
                "assumption":"Counts are inputs, not results of a combat simulation."}

    return build_audit, gem_variant, pob4agents_check, damage_budget
