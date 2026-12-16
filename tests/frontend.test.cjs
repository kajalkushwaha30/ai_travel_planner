// Cross-check the browser demo planner against independently calculated Flask fixtures.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
global.document = {addEventListener(){},querySelector(){return null;}};
global.crypto = require('node:crypto').webcrypto;
const {state,demoGenerate,tripFromPlan} = require('../travel_planner/static/app.js');
state.destinations = JSON.parse(fs.readFileSync(path.join(__dirname,'../travel_planner/static/destinations.json')));
const cases = JSON.parse(fs.readFileSync(path.join(__dirname,'frontend_cases.json')));
const d=new Date();d.setDate(d.getDate()+1);
const start=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
for(const item of cases){
  const plan=demoGenerate({...item.request,start_date:start});
  assert.equal(plan.budget.total,item.total);
  assert.deepEqual(plan.budget.categories,item.categories);
  assert.equal(plan.budget.status,item.status);
  assert.deepEqual(plan.days.map(d=>d.total),item.day_totals);
  assert.equal(plan.days.at(-1).accommodation,0);
  assert.equal(plan.days.length,item.request.days);
  const saved=tripFromPlan(plan);
  assert.equal(saved.versions[0].plan.budget.total,item.total);
  assert.equal(saved.version,1);
}
assert.throws(()=>demoGenerate({...cases[0].request,start_date:start,interests:[]}));
assert.throws(()=>demoGenerate({...cases[0].request,start_date:start,budget:NaN}));
console.log(`${cases.length} frontend/backend planning cases passed.`);
