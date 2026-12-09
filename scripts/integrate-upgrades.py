import json
import re
from pathlib import Path
from shutil import copyfile

root = Path("family-finance")
package_file = root / "package.json"
package_data = json.loads(package_file.read_text())
package_data.setdefault("dependencies", {}).update({
    "@capacitor/core": "^8.0.0",
    "@capacitor/app": "^8.0.0",
    "@capgo/capacitor-native-biometric": "^8.9.3",
    "@capgo/capacitor-printer": "^8.1.11",
})
package_data.setdefault("devDependencies", {}).update({
    "@capacitor/cli": "^8.0.0",
    "@capacitor/android": "^8.0.0",
})
package_file.write_text(json.dumps(package_data, indent=2) + "\n")

target = root / "src" / "upgrades"
target.mkdir(parents=True, exist_ok=True)
copyfile("upgrades/Upgrades.jsx", target / "Upgrades.jsx")

p = root / "src" / "App.jsx"
s = p.read_text()
old_import = "import { supabase, isConfigured } from './supabase'"
if "import Upgrades from './upgrades/Upgrades'" not in s:
    if old_import not in s:
        raise SystemExit("App.jsx import anchor not found")
    s = s.replace(old_import, old_import + "\nimport Upgrades from './upgrades/Upgrades'", 1)

native_imports = "\nimport { Capacitor } from '@capacitor/core'\nimport { App as CapacitorApp } from '@capacitor/app'\nimport { NativeBiometric } from '@capgo/capacitor-native-biometric'"
if "from '@capgo/capacitor-native-biometric'" not in s:
    s = s.replace("import Upgrades from './upgrades/Upgrades'", "import Upgrades from './upgrades/Upgrades'" + native_imports, 1)

if "const [biometricEnabled" not in s:
    anchor = "  const [inviteInput,setInviteInput] = useState('')\n"
    patch = anchor + """  const [biometricEnabled,setBiometricEnabled] = useState(()=>localStorage.getItem('family-finance-biometric-lock')==='true')
  const [isLocked,setIsLocked] = useState(()=>localStorage.getItem('family-finance-biometric-lock')==='true')
  const [biometricBusy,setBiometricBusy] = useState(false)
  const [biometricError,setBiometricError] = useState('')
"""
    if anchor not in s:
        raise SystemExit("Biometric state anchor not found")
    s = s.replace(anchor, patch, 1)

if "appStateChange" not in s:
    anchor = "  useEffect(()=>{ if(session) loadData() },[session,loadData])\n"
    patch = anchor + """  useEffect(()=>{
    if(session?.user && biometricEnabled) setIsLocked(true)
  },[session?.user?.id])
  useEffect(()=>{
    if(!biometricEnabled || !session || !Capacitor.isNativePlatform()) return
    let active = true
    let appStateHandle
    CapacitorApp.addListener('appStateChange', ({isActive})=>{
      if(active && !isActive) setIsLocked(true)
    }).then(handle=>{appStateHandle=handle}).catch(()=>{})
    const onVisibilityChange=()=>{if(document.visibilityState==='hidden')setIsLocked(true)}
    document.addEventListener('visibilitychange',onVisibilityChange)
    return ()=>{
      active=false
      document.removeEventListener('visibilitychange',onVisibilityChange)
      appStateHandle?.remove()
    }
  },[biometricEnabled,session])
"""
    if anchor not in s:
        raise SystemExit("Biometric lifecycle anchor not found")
    s = s.replace(anchor, patch, 1)

if "async function enableBiometricLock" not in s:
    anchor = "  async function signIn(e){"
    patch = """  async function enableBiometricLock(){
    setBiometricError('')
    if(!Capacitor.isNativePlatform()){setBiometricError('Biometric protection is available in the installed Android app.');return}
    setBiometricBusy(true)
    try{
      const availability=await NativeBiometric.isAvailable()
      if(!availability.isAvailable) throw new Error('No enrolled fingerprint or supported biometric is available on this device. Set up biometrics in Android settings first.')
      await NativeBiometric.verifyIdentity({reason:'Unlock Family Finance',subtitle:'Protect your household accounts',description:'Confirm your identity to enable app protection.'})
      localStorage.setItem('family-finance-biometric-lock','true')
      setBiometricEnabled(true)
      setIsLocked(false)
      setNotice('Biometric app lock enabled.')
    }catch(e){setBiometricError(e?.message||'Could not enable biometric protection.')}
    finally{setBiometricBusy(false)}
  }
  async function unlockWithBiometric(){
    setBiometricBusy(true);setBiometricError('')
    try{
      await NativeBiometric.verifyIdentity({reason:'Unlock Family Finance',subtitle:'Your family finances are protected'})
      setIsLocked(false)
    }catch(e){setBiometricError(e?.message||'Authentication was not completed.')}
    finally{setBiometricBusy(false)}
  }
  function disableBiometricLock(){
    localStorage.removeItem('family-finance-biometric-lock')
    setBiometricEnabled(false);setIsLocked(false);setBiometricError('')
    setNotice('Biometric app lock disabled.')
  }
  async function usePasswordInstead(){
    localStorage.removeItem('family-finance-biometric-lock')
    setBiometricEnabled(false);setIsLocked(false)
    await signOut()
  }
""" + anchor
    if anchor not in s:
        raise SystemExit("Biometric functions anchor not found")
    s = s.replace(anchor, patch, 1)

# Add both new destinations to the existing sidebar.
s = s.replace("['Family',Users]]", "['Family',Users],['Goals & Tools',PiggyBank],['Security',ShieldCheck]]", 1)
upgrades_render = '''      {tab==='Upgrades'&&<Upgrades familyId={familyId} accounts={accountBalances} transactions={transactions} onRefresh={loadData} userId={session.user.id}/> }'''
security_render = '''      {tab==='Security'&&<section className="panel section-gap"><PanelHead title="App security"/><p className="muted">Add an extra layer of protection when you leave Family Finance open on this phone.</p><div className="upgrade-item"><b>Fingerprint / biometric app lock</b><p>{biometricEnabled?'Enabled on this device. The app locks when it goes into the background.':'Disabled. Your normal account password remains your sign-in protection.'}</p>{biometricEnabled?<button className="secondary" onClick={disableBiometricLock}>Turn off biometric lock</button>:<button className="primary" onClick={enableBiometricLock} disabled={biometricBusy}>{biometricBusy?'Checking device…':'Enable biometric lock'}</button>}{biometricError&&<p className="error-banner">{biometricError}</p>}</div><p className="hint">Biometric locking uses Android's native authentication prompt. It does not replace your Supabase account password.</p></section>}'''
if "tab==='Upgrades'&&" not in s or "tab==='Security'&&" not in s:
    main_close = re.search(r"^\s*</main>", s, re.MULTILINE)
    if not main_close:
        raise SystemExit("App main content insertion point not found")
    position = main_close.start()
    if "tab==='Upgrades'&&" not in s:
        s = s[:position] + upgrades_render + "\n" + s[position:]
        position += len(upgrades_render) + 1
    if "tab==='Security'&&" not in s:
        s = s[:position] + security_render + "\n" + s[position:]

overlay_anchor = "    </main>\n    {showForm&&"
overlay = """    </main>
    {isLocked&&biometricEnabled&&session&&<div className="biometric-lock"><div className="biometric-lock-card"><div className="brand-mark"><ShieldCheck size={30}/></div><h2>Family Finance is locked</h2><p>Your household accounts are protected. Confirm your identity to continue.</p><button className="primary full" onClick={unlockWithBiometric} disabled={biometricBusy}>{biometricBusy?'Waiting for authentication…':'Unlock with biometrics'}</button>{biometricError&&<p className="error-banner">{biometricError}</p>}<button className="text-button full" onClick={usePasswordInstead}>Use account password instead</button></div></div>}
    {showForm&&"""
if "biometric-lock-card" not in s:
    if overlay_anchor not in s:
        raise SystemExit("Biometric overlay anchor not found")
    s = s.replace(overlay_anchor, overlay, 1)

# Rework the dashboard for a cleaner premium, mobile-first experience.
dashboard_render = r"""      {tab==='Dashboard'&&<>
        <section className="dashboard-intro">
          <div><span className="eyebrow">YOUR HOUSEHOLD, AT A GLANCE</span><h1>Good {new Date().getHours()<12?'morning':new Date().getHours()<18?'afternoon':'evening'}</h1><p>Here is your family’s money overview.</p></div>
          <div className="date-chip"><CalendarDays size={14}/> {new Date().toLocaleDateString('en-PK',{day:'numeric',month:'short',year:'numeric'})}</div>
        </section>
        <section className="dashboard-hero">
          <div className="hero-topline"><span><Wallet size={15}/> TOTAL AVAILABLE BALANCE</span><span className="hero-live"><i/> LIVE</span></div>
          <strong className="hero-balance">{money(totalBalance)}</strong>
          <div className="hero-caption">Across your family accounts</div>
          <div className="hero-actions">
            <button onClick={()=>openNewTransaction('income')}><span className="action-icon"><ArrowDownLeft size={17}/></span><span>Add income</span></button>
            <button onClick={()=>openNewTransaction('expense')}><span className="action-icon"><ArrowUpRight size={17}/></span><span>Add expense</span></button>
            <button onClick={()=>openNewTransaction('transfer')}><span className="action-icon"><ArrowLeftRight size={17}/></span><span>Transfer</span></button>
          </div>
          <div className="hero-orb hero-orb-one"/><div className="hero-orb hero-orb-two"/>
        </section>
        <section className="stats-grid dashboard-stats">
          <div className="stat-card income-stat"><div className="stat-heading"><span className="stat-dot income-dot"/><span>INCOME THIS MONTH</span><ArrowDownLeft size={17}/></div><strong>{money(income)}</strong><small>Money received this month</small></div>
          <div className="stat-card expense-stat"><div className="stat-heading"><span className="stat-dot expense-dot"/><span>SPENT THIS MONTH</span><ArrowUpRight size={17}/></div><strong>{money(expenses)}</strong><small>Household expenses this month</small></div>
        </section>
        <section className="content-grid dashboard-content">
          <Panel title="Recent activity" action={<button className="text-button" onClick={()=>setTab('Transactions')}>See all →</button>}>{transactions.length?<TransactionList items={transactions.slice(0,6)}/>:<Empty text="Your recent income and expenses will appear here."/>}</Panel>
          <Panel title="Your accounts" action={<button className="text-button" onClick={()=>setShowAccountForm(true)}>+ Add account</button>}>{accountBalances.length?accountBalances.map(a=><div className="account-row" key={a.id}><div className="account-icon"><Wallet size={17}/></div><div className="grow"><b>{a.name}</b><small>{accountLabel(a.account_type)}</small></div><strong>{money(a.balance)}</strong></div>):<Empty text="Add cash, bank or mobile wallet accounts."/>}</Panel>
        </section>
        <section className="panel section-gap dashboard-budget"><PanelHead title="Monthly budget progress" action={<button className="text-button" onClick={()=>setTab('Budgets')}>View budgets →</button>}/>{currentBudgets.length?currentBudgets.slice(0,4).map(b=><BudgetBar key={b.id} item={b}/>):<Empty text="Set a monthly budget to keep household spending on track."/>}</section>
        {spendByCategory.length>0&&<section className="panel section-gap dashboard-spend"><PanelHead title="Where your money goes" action={<button className="text-button" onClick={()=>setTab('Reports')}>Full report →</button>}/>{spendByCategory.slice(0,3).map(([category,amount],i)=><div className="spend-mini-row" key={category}><div className="spend-mini-head"><span><i className={'spend-dot spend-dot-'+i}/>{category}</span><strong>{money(amount)}</strong></div><div className="bar-track"><div className="bar-fill" style={{width:(expenses?Math.max(1,amount/expenses*100):0)+'%'}}/></div></div>)}</section>}
      </>}"""
import re
s, dashboard_count = re.subn(r"      \{tab==='Dashboard'&&<>.*?</>\}", lambda _: dashboard_render, s, count=1, flags=re.S)
if dashboard_count != 1:
    raise SystemExit("Could not replace existing dashboard section")
# Add an always-accessible five-item mobile navigation; the full drawer remains available for other sections.
mobile_nav = """    <nav className="mobile-bottom-nav">{[['Dashboard',LayoutDashboard],['Transactions',ReceiptText],['Upgrades',PiggyBank],['Accounts',Wallet],['Reports',ChartNoAxesColumn]].map(([name,Icon])=><button key={name} className={tab===name?'active':''} onClick={()=>setTab(name)}><Icon size={19}/><span>{name==='Transactions'?'Activity':name==='Upgrades'?'Goals':name}</span></button>)}</nav>
"""
if "mobile-bottom-nav" not in s:
    s=s.replace("      <footer>Family Finance",mobile_nav+"      <footer>Family Finance",1)
# Include native biometric permission in the freshly generated Android manifest.
p.write_text(s)
manifest = root / "android" / "app" / "src" / "main" / "AndroidManifest.xml"
if manifest.exists():
    manifest_text = manifest.read_text()
    permission = '    <uses-permission android:name="android.permission.USE_BIOMETRIC" />'
    if "android.permission.USE_BIOMETRIC" not in manifest_text:
        manifest_text = manifest_text.replace("<manifest", "<manifest", 1)
        close = manifest_text.find(">")
        manifest_text = manifest_text[:close+1] + "\n" + permission + manifest_text[close+1:]
        manifest.write_text(manifest_text)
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
.biometric-lock{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;padding:22px;background:linear-gradient(145deg,#0e3028f5,#153e31f7);backdrop-filter:blur(12px)}
.biometric-lock-card{width:min(100%,390px);padding:30px 24px;text-align:center;background:#fff;border:1px solid #e4eee7;border-radius:22px;box-shadow:0 25px 80px #061c15aa}
.biometric-lock-card .brand-mark{margin:0 auto 18px;width:58px;height:58px;display:grid;place-items:center}
.biometric-lock-card h2{font:800 22px Manrope,sans-serif;color:#173e31}
.biometric-lock-card p{color:#6c8074;line-height:1.6}
.biometric-lock-card .primary{width:100%;justify-content:center;margin:12px 0}
@media(max-width:700px){.upgrade-grid{grid-template-columns:1fr}.upgrade-tabs button{flex:1;font-size:11px;padding:9px 7px}}
@media print{.sidebar,.topbar,.upgrade-tabs,.upgrade-form,.delete-button,.primary,.secondary,footer{display:none!important}.main{margin:0;padding:0}.panel{box-shadow:none;border:0}.upgrade-item{break-inside:avoid}}
""")
