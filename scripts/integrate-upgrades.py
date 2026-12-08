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
if "table:'savings_goals'" not in s:
    if "      .on('postgres_changes',{event:'*',schema:'public',table:'family_members',filter:`family_id=eq.${family.id}`},()=>loadData())" not in s:
        raise SystemExit("Realtime subscription anchor not found")
    s = s.replace("      .on('postgres_changes',{event:'*',schema:'public',table:'family_members',filter:`family_id=eq.${family.id}`},()=>loadData())", "      .on('postgres_changes',{event:'*',schema:'public',table:'family_members',filter:`family_id=eq.${family.id}`},()=>loadData())\n      .on('postgres_changes',{event:'*',schema:'public',table:'savings_goals',filter:`family_id=eq.${family.id}`},()=>loadData())\n      .on('postgres_changes',{event:'*',schema:'public',table:'loans_debts',filter:`family_id=eq.${family.id}`},()=>loadData())\n      .on('postgres_changes',{event:'*',schema:'public',table:'loan_repayments',filter:`family_id=eq.${family.id}`},()=>loadData())\n      .on('postgres_changes',{event:'*',schema:'public',table:'assets',filter:`family_id=eq.${family.id}`},()=>loadData())\n      .on('postgres_changes',{event:'*',schema:'public',table:'liabilities',filter:`family_id=eq.${family.id}`},()=>loadData())")

s = s.replace("['Family',Users]]", "['Family',Users],['Upgrades',PiggyBank]]")
anchor = "      <footer>Family Finance · Private family records · PKR · Cloud sync enabled</footer>"
render = "      {tab==='Upgrades'&&<Upgrades familyId={familyId} accounts={accountBalances} transactions={transactions} onRefresh={loadData} userId={session.user.id}/> }\n" + anchor
if "tab==='Upgrades'&&<Upgrades" not in s:
    if anchor not in s:
        raise SystemExit("App.jsx render anchor not found")
    s = s.replace(anchor, render)
style = root / "src" / "style.css"
style.write_text(style.read_text() + """
.upgrade-tabs{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 20px}
.upgrade-tabs button{border:1px solid #e2eae4;background:#f7faf7;color:#526c5d;border-radius:10px;padding:10px 14px;font-weight:700}
.upgrade-tabs button.selected{background:#1d5945;color:#fff;border-color:#1d5945}
.upgrade-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:16px}
.upgrade-form{display:grid;gap:8px;align-content:start;background:#f8fbf8;border:1px solid #e8efe9;border-radius:13px;padding:16px}
.upgrade-form h4,.upgrade-grid h4{display:flex;align-items:center;gap:8px;margin:0 0 8px;color:#244d3b;font:700 14px Manrope,sans-serif}
.upgrade-form label{font-size:12px;font-weight:700;color:#52665b;margin-top:4px}
.upgrade-form input,.upgrade-form select{width:100%;padding:11px;border:1px solid #dce5de;border-radius:9px;background:#fff}
.upgrade-item{padding:13px 0;border-bottom:1px solid #edf2ee}
.upgrade-item p{font-size:12px;color:#697c70;margin:6px 0}
.upgrade-item small{display:block;margin:5px 0}
.upgrade-item .secondary{margin-top:8px}
.upgrade-foot{display:flex;align-items:center;gap:7px;font-size:11px;margin-top:18px}
@media(max-width:700px){.upgrade-grid{grid-template-columns:1fr}.upgrade-tabs button{flex:1;font-size:11px;padding:9px 7px}}
@media print{.sidebar,.topbar,.upgrade-tabs,.upgrade-form,.delete-button,.primary,.secondary,footer{display:none!important}.main{margin:0;padding:0}.panel{box-shadow:none;border:0}.upgrade-item{break-inside:avoid}}
""")
p.write_text(s)
