from pathlib import Path
from shutil import copyfile\nroot=Path('family-finance')\ntarget=root/'src/upgrades'\ntarget.mkdir(parents=True,exist_ok=True)\ncopyfile('upgrades/Upgrades.jsx', target/'Upgrades.jsx')\np=root/'src/App.jsx'
s=p.read_text()
if "import Upgrades from './upgrades/Upgrades'" not in s:
    s=s.replace("import { supabase, isConfigured } from './supabase'", "import { supabase, isConfigured } from './supabase'\nimport Upgrades from './upgrades/Upgrades'")
s=s.replace("['Family',Users]]", "['Family',Users],['Upgrades',PiggyBank]]")
anchor="      <footer>Family Finance · Private family records · PKR · Cloud sync enabled</footer>"
render="      {tab==='Upgrades'&&<Upgrades familyId={familyId} accounts={accountBalances} transactions={transactions} onRefresh={loadData} userId={session.user.id}/> }\n"+anchor
if "tab==='Upgrades'&&<Upgrades" not in s:
    if anchor not in s: raise SystemExit("Could not find app footer insertion point")
    s=s.replace(anchor,render)
p.write_text(s)
