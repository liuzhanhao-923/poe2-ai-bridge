from base64 import urlsafe_b64encode
import zlib
from xml.etree import ElementTree as ET
TEMPLATE="""<PathOfBuilding2>
<Build ascendClassName="Stormweaver" characterLevelAutoMode="false" className="Sorceress" level="70" mainSocketGroup="1" targetVersion="0_1" viewMode="TREE" />
<Tree activeSpec="1"><Spec ascendClassId="1" ascendancyInternalId="Sorceress1" classId="7" classInternalId="7" nodes="49759,2857,7998,39640" treeVersion="1_0" /></Tree>
<Skills activeSkillSet="1"><SkillSet id="1"><Skill enabled="true" mainActiveSkill="1" set1="true" set2="true"><Gem enabled="true" gemId="Metadata/Items/Gems/SkillGemFrostWall" level="17" nameSpec="Frost Wall" quality="0" skillId="FrostWallPlayer" variantId="FrostWall"/></Skill></SkillSet></Skills>
<Items activeItemSet="1"><ItemSet id="1"/></Items></PathOfBuilding2>"""
COTB = """Rarity: UNIQUE
Call of the Brotherhood
Topaz Ring
Item Level: 70
Implicits: 1
+25% to Lightning Resistance
+15 to Intelligence
30% increased Mana Regeneration Rate
25% increased Freeze Buildup
100% of Lightning Damage Converted to Cold Damage"""
def encode(root):
    return urlsafe_b64encode(zlib.compress(ET.tostring(root, encoding="utf-8"))).decode()

def sample(ring=False):
    root = ET.fromstring(TEMPLATE)
    items = root.find("Items")
    slots = items.find("ItemSet")
    slots.set("weaponSet","1")
    gear = {
        "Helmet": "Rarity: RARE\nDusk Dome\nGold Circlet\nItem Level: 70\nImplicits: 0\n+40 to Intelligence",
        "Amulet": "Rarity: RARE\nSoul Torc\nLapis Amulet\nItem Level: 70\nImplicits: 1\n+15 to Intelligence\n+40 to Intelligence\n+35 to Strength",
        "Ring 2": "Rarity: RARE\nMind Loop\nSapphire Ring\nItem Level: 70\nImplicits: 1\n+25% to Cold Resistance\n+30 to Intelligence",
        "Gloves": """Rarity: UNIQUE
Blueflame Bracers
Goldcast Cuffs
Item Level: 70
Implicits: 1
Grants Skill: Level 11 Frostflame
140% increased Armour and Energy Shield
100% of Fire Damage Converted to Cold Damage
+25% to Fire Resistance
+25% to Cold Resistance
Cold Damage from Hits also Contributes to Flammability and Ignite Magnitudes""",
        "Ring 1": COTB if ring else "Rarity: RARE\nSage Circle\nPrismatic Ring\nItem Level: 70\nImplicits: 1\n+10% to all Elemental Resistances\n+80 to maximum Mana\n+10% to all Elemental Resistances\n50% increased Mana Regeneration Rate"
    }
    for i,(k,v) in enumerate(gear.items(),1):
        item=ET.Element("Item",id=str(i))
        item.text="\n"+v+"\n"
        items.insert(i-1,item)
        ET.SubElement(slots,"Slot", name=k,itemId=str(i))
    return root

