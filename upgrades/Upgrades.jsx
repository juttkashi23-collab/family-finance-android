import React, { useEffect, useMemo, useState } from 'react'
import { Plus, Target, HandCoins, Landmark, Printer, Trash2, CheckCircle2 } from 'lucide-react'
import { supabase } from '../supabase'
import { Capacitor } from '@capacitor/core'
import { Printer as NativePrinter } from '@capgo/capacitor-printer'

const money = n => new Intl.NumberFormat('en-PK',{style:'currency',currency:'PKR',maximumFractionDigits:0}).format(Number(n||0))
async function printFinanceReport(){if(Capacitor.isNativePlatform()) await NativePrinter.printWebView({name:'Family Finance Report'}); else window.print()}
const today = () => {const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`}
const blankGoal = {name:'',target_amount:'',saved_amount:'0',target_date:'',notes:''}
const blankLoan = {direction:'lent',person_name:'',principal_amount:'',outstanding_amount:'',account_id:'',started_on:today(),due_date:'',notes:''}
const blankAsset = {name:'',asset_type:'property',current_value:'',valued_on:today(),notes:''}
const blankLiability = {name:'',liability_type:'other',outstanding_amount:'',due_date:'',notes:''}

export default function Upgrades({familyId,accounts,transactions,onRefresh,userId}) {
  const [section,setSection]=useState('Savings goals')
  const [goals,setGoals]=useState([])
  const [loans,setLoans]=useState([])
  const [assets,setAssets]=useState([])
  const [liabilities,setLiabilities]=useState([])
  const [repayments,setRepayments]=useState([])
  const [goal,setGoal]=useState(blankGoal)
  const [loan,setLoan]=useState(blankLoan)
  const [asset,setAsset]=useState(blankAsset)
  const [liability,setLiability]=useState(blankLiability)
  const [repay,setRepay]=useState({loan_id:'',account_id:'',amount:'',occurred_on:today(),notes:''})
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [busy,setBusy]=useState(false)

  async function load(){
    if(!familyId)return
    setBusy(true);setError('')
    const results=await Promise.all([
      supabase.from('savings_goals').select('*').eq('family_id',familyId).order('created_at',{ascending:false}),
      supabase.from('loans_debts').select('*').eq('family_id',familyId).order('started_on',{ascending:false}),
      supabase.from('loan_repayments').select('*').eq('family_id',familyId).order('occurred_on',{ascending:false}),
      supabase.from('assets').select('*').eq('family_id',familyId).order('created_at',{ascending:false}),
      supabase.from('liabilities').select('*').eq('family_id',familyId).order('created_at',{ascending:false})
    ])
    const failed=results.find(x=>x.error)
    if(failed)setError(failed.error.message)
    else {setGoals(results[0].data||[]);setLoans(results[1].data||[]);setRepayments(results[2].data||[]);setAssets(results[3].data||[]);setLiabilities(results[4].data||[])}
    setBusy(false)
  }
  useEffect(()=>{load()},[familyId])
  async function save(table,payload,reset){
    setError('');setNotice('')
    const cleanPayload=Object.fromEntries(Object.entries(payload).map(([key,value])=>[key,(key==='target_date'||key==='due_date')&&value===''?null:value]));const {error}=await supabase.from(table).insert({...cleanPayload,family_id:familyId})
    if(error){setError(error.message);return}
    reset();await load();onRefresh?.();setNotice('Saved successfully.')
  }
  async function contribute(g){
    const amount=Number(prompt('How much are you adding to this goal? (PKR)')||0)
    if(!amount||amount<=0)return
    const {error}=await supabase.from('savings_goals').update({saved_amount:Number(g.saved_amount)+amount,status:Number(g.saved_amount)+amount>=Number(g.target_amount)?'completed':'active'}).eq('id',g.id).eq('family_id',familyId)
    if(error)setError(error.message);else{await load();setNotice('Savings progress updated.')}
  }
  async function makeRepayment(e){
    e.preventDefault();const item=loans.find(x=>x.id===repay.loan_id);const amount=Number(repay.amount)
    if(!item||!repay.account_id||amount<=0||amount>Number(item.outstanding_amount)){setError('Choose a loan, account and a valid amount not exceeding the outstanding balance.');return}
    setError('')
    const {error:re}=await supabase.from('loan_repayments').insert({...repay,amount,family_id:familyId,created_by:userId})
    if(re){setError(re.message);return}
    const {error:le}=await supabase.from('loans_debts').update({outstanding_amount:Number(item.outstanding_amount)-amount,status:Number(item.outstanding_amount)-amount<=0?'settled':'active'}).eq('id',item.id).eq('family_id',familyId)
    if(le){setError('Repayment was recorded, but the loan balance update failed: '+le.message);await load();return}
    const {error:te}=await supabase.from('transactions').insert({family_id:familyId,transaction_type:item.direction==='lent'?'income':'expense',amount,category:'Loan repayment',description:(item.direction==='lent'?'Received from ':'Paid to ')+item.person_name,account_id:repay.account_id,occurred_on:repay.occurred_on,created_by:userId})
    if(te)setNotice('Repayment and loan balance saved. Add the account transaction manually: '+te.message)
    else setNotice('Repayment recorded and account balance updated.')
    setRepay({loan_id:'',account_id:'',amount:'',occurred_on:today(),notes:''});await load();onRefresh?.()
  }
  const assetTotal=assets.reduce((s,x)=>s+Number(x.current_value),0)
  const liabilityTotal=liabilities.reduce((s,x)=>s+Number(x.outstanding_amount),0)
  const loanReceivable=loans.filter(x=>x.direction==='lent').reduce((s,x)=>s+Number(x.outstanding_amount),0)
  const loanPayable=loans.filter(x=>x.direction==='borrowed').reduce((s,x)=>s+Number(x.outstanding_amount),0)
  const cashTotal=accounts.reduce((s,a)=>s+Number(a.balance||0),0)
  const netWorth=assetTotal+loanReceivable+cashTotal-liabilityTotal-loanPayable
  const monthly=useMemo(()=>{const m={};transactions.filter(t=>t.occurred_on?.slice(0,7)===today().slice(0,7)&&t.transaction_type!=='transfer').forEach(t=>{const key=(t.transaction_type==='income'?'Income · ':'Expense · ')+(t.category||'Uncategorised');m[key]=(m[key]||0)+Number(t.amount)});return Object.entries(m).sort((a,b)=>b[1]-a[1])},[transactions]); const monthTotals=useMemo(()=>{const totals={income:0,expense:0};transactions.filter(t=>t.transaction_type!=='transfer').forEach(t=>{const month=t.occurred_on?.slice(0,7);if(month===today().slice(0,7))totals[t.transaction_type]+=Number(t.amount)});return totals},[transactions]); const previousTotals=useMemo(()=>{const d=new Date();d.setDate(1);d.setMonth(d.getMonth()-1);const key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;const totals={income:0,expense:0};transactions.filter(t=>t.transaction_type!=='transfer'&&t.occurred_on?.slice(0,7)===key).forEach(t=>{totals[t.transaction_type]+=Number(t.amount)});return totals},[transactions])
  const monthlyTrend=useMemo(()=>{const now=new Date();return Array.from({length:6},(_,i)=>{const d=new Date(now.getFullYear(),now.getMonth()-5+i,1);const key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;const row={label:d.toLocaleDateString('en',{month:'short'}),income:0,expense:0};transactions.filter(t=>t.occurred_on?.slice(0,7)===key&&t.transaction_type!=='transfer').forEach(t=>{row[t.transaction_type]+=Number(t.amount||0)});return row})},[transactions])
  const expenseCategories=useMemo(()=>{const rows={};transactions.filter(t=>t.occurred_on?.slice(0,7)===today().slice(0,7)&&t.transaction_type==='expense').forEach(t=>{const k=t.category||'Other';rows[k]=(rows[k]||0)+Number(t.amount||0)});return Object.entries(rows).sort((a,b)=>b[1]-a[1]).slice(0,5)},[transactions])
  const expenseTotal=expenseCategories.reduce((n,x)=>n+x[1],0)
  const donutStyle=useMemo(()=>{let start=0;const colors=['#e7ad4d','#28bd78','#438ce0','#a47be8','#d86d55'];const parts=expenseCategories.map((x,i)=>{const end=start+(expenseTotal?x[1]/expenseTotal*100:0);const part=`${colors[i%colors.length]} ${start}% ${end}%`;start=end;return part});return {background:parts.length?`conic-gradient(${parts.join(',')})`:'#293731'}},[expenseCategories,expenseTotal])
  const tabs=['Savings goals','Loans & debts','Net worth','Analytics']
  return <section className="panel section-gap">
    <div className="panel-head"><div><h3>Family Finance tools</h3><p className="muted">Savings, liabilities and a clearer view of your finances</p></div><button className="secondary" onClick={printFinanceReport}><Printer size={15}/> PDF / Print</button></div>
    <div className="upgrade-tabs">{tabs.map(x=><button key={x} className={section===x?'selected':''} onClick={()=>setSection(x)}>{x}</button>)}</div>
    {(error||notice)&&<div className={error?'error-banner':'notice'}>{error||notice}</div>}
    {busy&&<p className="muted">Loading your finance tools…</p>}
    {section==='Savings goals'&&<div className="upgrade-grid">
      <form className="upgrade-form" onSubmit={e=>{e.preventDefault();save('savings_goals',{...goal,target_amount:Number(goal.target_amount),saved_amount:Number(goal.saved_amount)},()=>setGoal(blankGoal))}}>
        <h4><Target size={17}/> Create a savings goal</h4><label>Goal name</label><input required maxLength="80" value={goal.name} onChange={e=>setGoal({...goal,name:e.target.value})} placeholder="Emergency fund, car, holiday"/>
        <label>Target amount (PKR)</label><input required min="1" type="number" value={goal.target_amount} onChange={e=>setGoal({...goal,target_amount:e.target.value})}/>
        <label>Already saved (PKR)</label><input min="0" type="number" value={goal.saved_amount} onChange={e=>setGoal({...goal,saved_amount:e.target.value})}/>
        <label>Target date (optional)</label><input type="date" value={goal.target_date} onChange={e=>setGoal({...goal,target_date:e.target.value})}/>
        <button className="primary"><Plus size={15}/> Save goal</button>
      </form>
      <div><h4>Your savings goals</h4>{goals.length?goals.map(g=>{const pct=Math.min(100,Number(g.saved_amount)/Number(g.target_amount)*100);return <div className="upgrade-item goal-progress-card" key={g.id}><div className="goal-card-top"><div><b>{g.name}</b><p>{money(g.saved_amount)} saved of {money(g.target_amount)}</p></div><div className="goal-ring" style={{'--goal-pct':pct+'%'}}><b>{Math.round(pct)}%</b></div></div><div className="bar-track"><div className="bar-fill" style={{width:pct+'%'}}/></div><small className="muted">{g.target_date?'Target: '+g.target_date:'No target date'}</small><div><button className="secondary" onClick={()=>contribute(g)}>Add savings</button><button className="delete-button" onClick={async()=>{if(confirm('Delete this savings goal?')){await supabase.from('savings_goals').delete().eq('id',g.id);load()}}}><Trash2 size={15}/></button></div></div>}):<p className="muted">No goals yet. Create your first savings target.</p>}</div>
    </div>}
    {section==='Loans & debts'&&<div className="upgrade-grid">
      <form className="upgrade-form" onSubmit={async e=>{e.preventDefault();const principal=Number(loan.principal_amount);const accountId=loan.account_id||accounts[0]?.id;if(!accountId||principal<=0){setError('Choose an account and enter a valid amount.');return}setError('');const payload={...loan,due_date:loan.due_date||null,principal_amount:principal,outstanding_amount:Number(loan.outstanding_amount||principal),account_id:accountId,family_id:familyId};const {data:created,error:loanError}=await supabase.from('loans_debts').insert(payload).select('id').single();if(loanError){setError(loanError.message);return}const {error:txError}=await supabase.from('transactions').insert({family_id:familyId,transaction_type:loan.direction==='lent'?'expense':'income',amount:principal,category:loan.direction==='lent'?'Money lent':'Loan received',description:(loan.direction==='lent'?'Money lent to ':'Borrowed from ')+loan.person_name,account_id:accountId,occurred_on:loan.started_on||today(),created_by:userId});if(txError){await supabase.from('loans_debts').delete().eq('id',created.id).eq('family_id',familyId);setError('Could not record the account movement, so the loan was not saved: '+txError.message);return}setLoan(blankLoan);await load();onRefresh?.();setNotice('Loan saved and account balance updated.')}}>
        <h4><HandCoins size={17}/> Add a loan or debt</h4><label>Type</label><select value={loan.direction} onChange={e=>setLoan({...loan,direction:e.target.value})}><option value="lent">Money I lent (to receive)</option><option value="borrowed">Money I borrowed (to repay)</option></select>
        <label>Person / lender</label><input required value={loan.person_name} onChange={e=>setLoan({...loan,person_name:e.target.value})}/>
        <label>Amount (PKR)</label><input required min="1" type="number" value={loan.principal_amount} onChange={e=>setLoan({...loan,principal_amount:e.target.value,outstanding_amount:e.target.value})}/>
        <label>Related account</label><select required value={loan.account_id} onChange={e=>setLoan({...loan,account_id:e.target.value})}><option value="">Choose account</option>{accounts.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select>
        <label>Due date (optional)</label><input type="date" value={loan.due_date} onChange={e=>setLoan({...loan,due_date:e.target.value})}/>
        <button className="primary"><Plus size={15}/> Save loan / debt</button>
      </form>
      <div><h4>Outstanding balances</h4>{loans.length?loans.map(x=><div className="upgrade-item" key={x.id}><b>{x.person_name}</b><p>{x.direction==='lent'?'You are owed':'You owe'} · {money(x.outstanding_amount)} <span className="role-pill">{x.status}</span></p><small className="muted">{x.due_date?'Due '+x.due_date:'No due date'}</small></div>):<p className="muted">No loans or debts recorded.</p>}
      <form className="upgrade-form" onSubmit={makeRepayment}><h4>Record a repayment</h4><label>Loan / debt</label><select required value={repay.loan_id} onChange={e=>setRepay({...repay,loan_id:e.target.value})}><option value="">Choose</option>{loans.filter(x=>x.status==='active').map(x=><option key={x.id} value={x.id}>{x.person_name} · {x.direction} · {money(x.outstanding_amount)}</option>)}</select><label>Amount (PKR)</label><input required type="number" min="1" value={repay.amount} onChange={e=>setRepay({...repay,amount:e.target.value})}/><label>Account</label><select required value={repay.account_id} onChange={e=>setRepay({...repay,account_id:e.target.value})}><option value="">Choose account</option>{accounts.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select><button className="primary">Record repayment</button></form></div>
    </div>}
    {section==='Net worth'&&<><div className="stats-grid three"><div className="stat-card"><span>Assets + cash + money owed</span><strong>{money(assetTotal+cashTotal+loanReceivable)}</strong></div><div className="stat-card"><span>Debts + liabilities</span><strong>{money(liabilityTotal+loanPayable)}</strong></div><div className="stat-card"><span>Estimated net worth</span><strong>{money(netWorth)}</strong></div></div><div className="upgrade-grid">
      <form className="upgrade-form" onSubmit={e=>{e.preventDefault();save('assets',{...asset,current_value:Number(asset.current_value)},()=>setAsset(blankAsset))}}><h4><Landmark size={17}/> Add an asset</h4><label>Asset name</label><input required value={asset.name} onChange={e=>setAsset({...asset,name:e.target.value})}/><label>Type</label><select value={asset.asset_type} onChange={e=>setAsset({...asset,asset_type:e.target.value})}><option value="property">Property</option><option value="vehicle">Vehicle</option><option value="investment">Investment</option><option value="other">Other</option></select><label>Current value (PKR)</label><input required type="number" min="0" value={asset.current_value} onChange={e=>setAsset({...asset,current_value:e.target.value})}/><button className="primary">Save asset</button></form>
      <div><h4>Assets</h4>{assets.map(x=><div className="upgrade-item" key={x.id}><b>{x.name}</b><strong>{money(x.current_value)}</strong><button className="delete-button" onClick={async()=>{if(confirm('Delete asset?')){await supabase.from('assets').delete().eq('id',x.id);load()}}}><Trash2 size={15}/></button></div>)}</div>
      <form className="upgrade-form" onSubmit={e=>{e.preventDefault();save('liabilities',{...liability,outstanding_amount:Number(liability.outstanding_amount)},()=>setLiability(blankLiability))}}><h4>Add other liability</h4><label>Name</label><input required value={liability.name} onChange={e=>setLiability({...liability,name:e.target.value})}/><label>Type</label><select value={liability.liability_type} onChange={e=>setLiability({...liability,liability_type:e.target.value})}><option value="other">Other</option><option value="credit_card">Credit card</option><option value="mortgage">Mortgage</option><option value="installment">Installment</option></select><label>Outstanding amount (PKR)</label><input required type="number" min="0" value={liability.outstanding_amount} onChange={e=>setLiability({...liability,outstanding_amount:e.target.value})}/><button className="primary">Save liability</button></form>
      <div><h4>Liabilities</h4>{liabilities.map(x=><div className="upgrade-item" key={x.id}><b>{x.name}</b><strong>{money(x.outstanding_amount)}</strong><button className="delete-button" onClick={async()=>{if(confirm('Delete liability?')){await supabase.from('liabilities').delete().eq('id',x.id);load()}}}><Trash2 size={15}/></button></div>)}</div>
    </div></>}
    {section==='Analytics'&&<div className="analytics-suite">
      <div className="report-total"><span>Current month income minus expenses</span><strong>{money(monthTotals.income-monthTotals.expense)}</strong></div>
      <div className="stats-grid three"><div className="stat-card"><span>This month income</span><strong>{money(monthTotals.income)}</strong></div><div className="stat-card"><span>This month expenses</span><strong>{money(monthTotals.expense)}</strong></div><div className="stat-card"><span>Previous month net flow</span><strong>{money(previousTotals.income-previousTotals.expense)}</strong></div></div>
      <div className="analytics-grid">
        <div className="upgrade-chart-card"><h4>Expense breakdown</h4><div className="donut-layout"><div className="donut-chart" style={donutStyle}><div className="donut-hole"><b>{money(expenseTotal)}</b><small>This month</small></div></div><div className="donut-legend">{expenseCategories.length?expenseCategories.map(([name,value],i)=><div key={name}><i className={`legend-dot legend-${i}`}/><span>{name}</span><b>{expenseTotal?Math.round(value/expenseTotal*100):0}%</b></div>):<p className="muted">Add expenses to see categories.</p>}</div></div></div>
        <div className="upgrade-chart-card"><h4>Income vs expenses · last 6 months</h4><div className="monthly-bars">{monthlyTrend.map(m=>{const max=Math.max(1,...monthlyTrend.flatMap(x=>[x.income,x.expense]));return <div className="month-column" key={m.label}><div className="bar-pair"><i className="month-income" style={{height:Math.max(2,m.income/max*100)+'%'}}/><i className="month-expense" style={{height:Math.max(2,m.expense/max*100)+'%'}}/></div><small>{m.label}</small></div>})}</div><div className="chart-legend"><span><i className="month-income"/> Income</span><span><i className="month-expense"/> Expenses</span></div></div>
      </div>
      <div className="upgrade-chart-card"><h4>Top spending categories</h4>{expenseCategories.length?expenseCategories.map(([name,value],i)=><div className="category-chart-row" key={name}><div><i className={`legend-dot legend-${i}`}/><b>{name}</b><strong>{money(value)}</strong></div><div className="category-track"><i style={{width:(expenseTotal?value/expenseTotal*100:0)+'%'}}/></div></div>):<p className="muted">Add expenses to see your spending breakdown.</p>}</div>
      <button className="secondary" onClick={printFinanceReport}><Printer size={15}/> Print this report / Save as PDF</button>
    </div>}
    <div className="muted upgrade-foot"><CheckCircle2 size={14}/> Data is synced to your private family workspace.</div>
  </section>
}
