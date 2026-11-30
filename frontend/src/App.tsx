import {BrowserRouter,Routes,Route,useLocation} from 'react-router-dom';
import {AppProvider,useApp} from './context/AppContext';
import {Layout} from './components/Layout';
import {Loading} from './components/Common';
import Login from './pages/Login';
import Triage from './pages/Triage';
import Sessions from './pages/Sessions';
import {lazy,Suspense,useEffect} from 'react';
const Models=lazy(()=>import('./pages/Models'));

import Feedback from './pages/Feedback';
import Audit from './pages/Audit';
import Data from './pages/Data';
import Admin from './pages/Admin';
function ScrollReset(){const {pathname}=useLocation();useEffect(()=>{window.scrollTo(0,0)},[pathname]);return null}
function Router(){const {user,loading}=useApp();if(loading)return <Loading/>;if(!user)return <Login/>;return <BrowserRouter><ScrollReset/><Routes><Route element={<Layout/>}><Route index element={<Triage/>}/><Route path="sessions" element={<Sessions/>}/><Route path="models" element={<Suspense fallback={<Loading/>}><Models/></Suspense>}/><Route path="feedback" element={<Feedback/>}/><Route path="audit" element={<Audit/>}/><Route path="data" element={<Data/>}/><Route path="admin" element={<Admin/>}/><Route path="*" element={<Triage/>}/></Route></Routes></BrowserRouter>}
export default function App(){return <AppProvider><Router/></AppProvider>}
