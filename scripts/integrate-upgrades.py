from pathlib import Path
from shutil import copyfile

root = Path("family-finance")
target = root / "src" / "upgrades"
target.mkdir(parents=True, exist_ok=True)
copyfile("upgrades/Upgrades.jsx", target / "Upgrades.jsx")

p = root / "src" / "App.jsx"
s = p.read_text()
old_import = "import { supabase, isConfigured } from './supabase'"
new_import = old_import + "\nimport Upgrades from './upgrades/Upgrades'"
if "import Upgrades from './upgrades/Upgrades'" not in s:
    if old_import not in s:
        raise SystemExit("App.jsx import anchor not found")
    s = s.replace(old_import, new_import)

realtime_anchor = "      .on('postgres_changes',{event:'*',schema:'public',table:'recurring_transactions',filter:\`family_id=eq.\${family.id}\`},()=>loadData())"
realtime_add = realtime_anchor + "\n" + "\n".join([
    "      .on('postgres_changes',{event:'*',schema:'public',table:'savings_goals',filter:\`family_id=eq.\${family.id}\`},()=>loadData())",
    "      .on('postgres_changes',{event:'*',schema:'public',table:'loans_debts',filter:\`family_id=eq.\${family.id}\`},()=>loadData())",
    "      .on('postgres_changes',{event:'*',schema:'public',table:'loan_repayments',filter:\`family_id=eq.\${family.id}\`},()=>loadData())",
    "      .on('postgres_changes',{event:'*',schema:'public',table:'assets',filter:\`family_id=eq.\${family.id}\`},()=>loadData())",
    "      .on('postgres_changes',{event:'*',schema:'public',table:'liabilities',filter:\`family_id=eq.\${family.id}\`},()=>loadData())"
])
if realtime_anchor in s:
    s = s.replace(realtime_anchor, realtime_add)

s = s.replace("['Family',Users]]", "['Family',Users],['Upgrades',PiggyBank]]")
anchor = "      <footer>Family Finance · Private family records · PKR · Cloud sync enabled</footer>"
render = "      {tab==='Upgrades'&&<Upgrades familyId={familyId} accounts={accountBalances} transactions={transactions} onRefresh={loadData} userId={session.user.id}/> }\n" + anchor
if "tab==='Upgrades'&&<Upgrades" not in s:
    if anchor not in s:
        raise SystemExit("App.jsx render anchor not found")
    s = s.replace(anchor, render)
p.write_text(s)
