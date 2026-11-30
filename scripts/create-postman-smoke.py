"""Author executable regression requests; transient JWTs arrive over stdin at run time."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent.parent/'postman/collections/Anomaly Watch Smoke'
(root/'.resources').mkdir(parents=True,exist_ok=True)
(root/'.resources/definition.yaml').write_text('''$kind: collection
name: Anomaly Watch Smoke
variables:
  - key: base_url
    value: 'http://localhost:8080/api/v1'
''')
def request(order,name,method,path,expected=200,token='analyst_token',body=None,assertions=''):
 s=f"$kind: http-request\nname: '{name}'\norder: {order*1000}\nmethod: {method}\nurl: '{{{{base_url}}}}{path}'\n"
 if token:s+=f"headers:\n  - key: Authorization\n    value: 'Bearer {{{{{token}}}}}'\n"
 if body is not None:
  if token:s+="  - key: Content-Type\n    value: application/json\n"
  else:s+="headers:\n  - key: Content-Type\n    value: application/json\n"
  s+="body:\n  type: json\n  content: |-\n"+'\n'.join('    '+line for line in json.dumps(body,indent=2).splitlines())+'\n'
 code=f"pm.test('HTTP {expected}', () => pm.response.to.have.status({expected}));\n"+assertions
 s+="scripts:\n  - type: afterResponse\n    language: text/javascript\n    code: |-\n"+'\n'.join('      '+line for line in code.splitlines())+'\n'
 (root/f'{order:02d}-{name.lower().replace(" ","-")}.request.yaml').write_text(s)
request(1,'Unauthenticated sessions','GET','/sessions',401,None)
request(2,'Current analyst','GET','/auth/me',assertions="pm.test('No password material', () => {const d=pm.response.json(); pm.expect(d.username).to.eql('analyst'); pm.expect(d).not.to.have.property('passwordHash');});")
request(3,'Statistics definition','GET','/sessions/statistics',assertions="pm.test('FPR uses labelled normals', () => {const d=pm.response.json(); pm.expect(d.fprDefinition).to.include('FP / (FP + TN)'); if(d.labelledNormals>0) pm.expect(d.fpr).to.be.closeTo(d.falsePositives/d.labelledNormals, 1e-9);});")
request(4,'Ranked queue','GET','/sessions/ranked?threshold=0.6',assertions="pm.test('Scores ranked and bounded', () => {const s=pm.response.json().items; for(let i=0;i<s.length;i++){pm.expect(s[i].score).to.be.within(0.6,1); if(i)pm.expect(s[i-1].score).to.be.at.least(s[i].score);}});")
request(5,'Session evidence','GET','/sessions/{{test_session}}',assertions="pm.test('Chronological event evidence', () => {const d=pm.response.json(); pm.expect(d.events.length).to.be.above(0); pm.expect(d.explanation).to.be.a('string'); for(let i=1;i<d.events.length;i++)pm.expect(Date.parse(d.events[i].timestamp)).to.be.at.least(Date.parse(d.events[i-1].timestamp));});")
request(6,'Confirm anomaly','POST','/feedback',body={'sessionId':'{{test_session}}','decision':'CONFIRMED','comment':'Postman synthetic smoke review','model':'hybrid'},assertions="pm.test('Decision saved', () => pm.expect(pm.response.json().status).to.eql('CONFIRMED'));")
request(7,'Prevent conflicting review','POST','/feedback',409,body={'sessionId':'{{test_session}}','decision':'DISMISSED'})
request(8,'Feedback history','GET','/feedback',assertions="pm.test('Immutable decision recorded', () => pm.expect(pm.response.json().items.some(f=>f.sessionId===pm.variables.get('test_session'))).to.eql(true));")
request(9,'Analyst audit forbidden','GET','/audit',403)
request(10,'Admin audit','GET','/audit',token='admin_token',assertions="pm.test('Audit captures decision', () => pm.expect(pm.response.json().items.some(a=>a.entity===pm.variables.get('test_session')&&a.action==='SESSION_CONFIRMED')).to.eql(true));")
request(11,'Measured model metrics','GET','/models/comparison',assertions="pm.test('Three genuinely trained models', () => {const m=pm.response.json().models;pm.expect(m).to.have.lengthOf(3);m.forEach(v=>{pm.expect(v.status).to.eql('TRAINED');pm.expect(v.metrics.trainingLoss.length).to.be.above(0);});});")
request(12,'Analyst model switch forbidden','PUT','/models/active',403,body={'model':'lstm'})
request(13,'Logout','POST','/auth/logout')
request(14,'Revoked JWT rejected','GET','/auth/me',401)
