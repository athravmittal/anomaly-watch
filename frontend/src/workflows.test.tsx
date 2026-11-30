import {beforeEach,afterEach,describe,it,expect,vi} from 'vitest';
import {render,screen,waitFor,cleanup} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {MemoryRouter} from 'react-router-dom';
import {AppProvider} from './context/AppContext';
import Sessions from './pages/Sessions';
import Feedback from './pages/Feedback';
import Audit from './pages/Audit';
import {Layout} from './components/Layout';
const calls:{path:string;options:RequestInit}[]=[];
const sessions=[{id:'S-20417',userId:'ACM2278',department:'Finance',score:.97,startedAt:'2026-10-27T08:12:00Z',endedAt:'2026-10-27T22:09:00Z',status:'PENDING',topSignal:'Device connect + File copy',architecture:'hybrid',datasetId:'demo',versionId:'version'}];
let role='ADMIN';let decided=false;
beforeEach(()=>{calls.length=0;role='ADMIN';decided=false;vi.stubGlobal('fetch',vi.fn(async(path:string,options:RequestInit={})=>{calls.push({path,options});let data:unknown={};if(path.endsWith('/auth/me'))data={id:'admin',username:'admin',displayName:'Security Analyst',roles:[role]};else if(path.includes('/models/active'))data={model:'hybrid',datasetId:'demo'};else if(path.match(/\/sessions\/S-/))data={...sessions[0],status:decided?'CONFIRMED':'PENDING',events:[{timestamp:'2026-10-27T21:52:00Z',type:'File copy',resource:'/finance/payroll',description:'312 files',importance:.95,attention:.7}],explanation:'File copy contributes reconstruction error.'};else if(path.includes('/sessions?'))data={items:path.includes('status=CONFIRMED')&&!decided?[]:sessions,total:1};else if(path.endsWith('/feedback')&&options.method==='POST'){decided=true;data={message:'Decision saved'}}else if(path.includes('/feedback?'))data={items:[],total:0};return new Response(JSON.stringify(data),{status:200,headers:{'Content-Type':'application/json'}})}));});
afterEach(()=>{cleanup();vi.unstubAllGlobals()});
function renderPage(component:React.ReactNode){return render(<AppProvider><MemoryRouter>{component}</MemoryRouter></AppProvider>)}
describe('Analyst workflows',()=>{
 it('renders all five navigation destinations',async()=>{renderPage(<Layout/>);expect(await screen.findByText('Security Analyst')).toBeInTheDocument();for(const label of ['Triage Queue','All Sessions','Model Compare','Feedback Log','Audit Trail'])expect(screen.getByText(label).closest('a')).toHaveAttribute('href');});
 it('filters sessions through the backend query',async()=>{renderPage(<Sessions/>);await screen.findByText('S-20417');await userEvent.click(screen.getByRole('button',{name:'Confirmed'}));await screen.findByText('No sessions match your search and filters.');expect(calls.some(c=>c.path.includes('status=CONFIRMED'))).toBe(true)});
 it('searches session and user IDs through the backend',async()=>{renderPage(<Sessions/>);await screen.findByText('S-20417');await userEvent.type(screen.getByLabelText('Search sessions'),'ACM');await waitFor(()=>expect(calls.some(c=>c.path.includes('search=ACM'))).toBe(true))});
 it('opens session evidence and saves an analyst decision',async()=>{renderPage(<Sessions/>);await userEvent.click(await screen.findByText('S-20417'));expect(await screen.findByText('/finance/payroll')).toBeInTheDocument();await userEvent.type(screen.getByLabelText('Analyst comment'),'Investigated with owner');await userEvent.click(screen.getByRole('button',{name:'Confirm anomaly'}));await screen.findByText('Anomaly confirmed. Feedback and audit records saved.');const request=calls.find(c=>c.path.endsWith('/feedback')&&c.options.method==='POST');expect(JSON.parse(request?.options.body as string)).toMatchObject({sessionId:'S-20417',decision:'CONFIRMED',comment:'Investigated with owner',reconsider:false})});
 it('explains the empty feedback state',async()=>{renderPage(<Feedback/>);expect(await screen.findByText(/No decisions yet/)).toBeInTheDocument()});
 it('restricts audit rendering to administrators',async()=>{role='ANALYST';renderPage(<Audit/>);expect(await screen.findByText(/Audit history requires the ADMIN role/)).toBeInTheDocument();expect(calls.some(c=>c.path.includes('/audit?'))).toBe(false)});
});
