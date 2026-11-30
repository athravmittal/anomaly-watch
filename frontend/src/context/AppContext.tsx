import {createContext,useContext,useEffect,useState,useCallback} from 'react';
import type {ReactNode} from 'react';
import {api} from '../services/api';
import type {User,Architecture} from '../types';
interface AppState {user:User|null;loading:boolean;model:Architecture;datasetId:string;revision:number;refresh:()=>void;login:(username:string,password:string)=>Promise<void>;logout:()=>Promise<void>;selectModel:(model:Architecture)=>Promise<void>;can:(...roles:string[])=>boolean;notice:(message:string)=>void}
const Context=createContext<AppState|null>(null);
export function AppProvider({children}:{children:ReactNode}){
 const [user,setUser]=useState<User|null>(null),[loading,setLoading]=useState(true),[model,setModel]=useState<Architecture>('hybrid'),[datasetId,setDataset]=useState('demo'),[revision,setRevision]=useState(0),[toast,setToast]=useState('');
 const refresh=useCallback(()=>setRevision(x=>x+1),[]);
 const notice=useCallback((message:string)=>setToast(message),[]);
 const loadActive=useCallback(async()=>{const r=await api<{model:Architecture;datasetId:string}>('/models/active');setModel(r.model);setDataset(r.datasetId)},[]);
 useEffect(()=>{api<User>('/auth/me').then(u=>{setUser(u);return loadActive()}).catch(()=>setUser(null)).finally(()=>setLoading(false));const handler=()=>setUser(null);window.addEventListener('aw:unauthorized',handler);return()=>window.removeEventListener('aw:unauthorized',handler)},[loadActive]);
 useEffect(()=>{if(user)loadActive().catch(e=>notice(e.message))},[revision,user,loadActive,notice]);
 useEffect(()=>{if(toast){const timer=setTimeout(()=>setToast(''),5000);return()=>clearTimeout(timer)}},[toast]);
 async function login(username:string,password:string){const r=await api<{user:User}>('/auth/login',{method:'POST',body:JSON.stringify({username,password})});setUser(r.user);await loadActive()}
 async function logout(){await api('/auth/logout',{method:'POST'});setUser(null)}
 async function selectModel(value:Architecture){await api('/models/active',{method:'PUT',body:JSON.stringify({model:value})});setModel(value);refresh();notice('Active model updated')}
 const can=(...roles:string[])=>!!user&&roles.some(r=>user.roles.includes(r));
 return <Context.Provider value={{user,loading,model,datasetId,revision,refresh,login,logout,selectModel,can,notice}}>{children}{toast&&<div role="status" className="toast">{toast}<button aria-label="Close message" onClick={()=>setToast('')}>×</button></div>}</Context.Provider>
}
export function useApp(){const state=useContext(Context);if(!state)throw new Error('AppProvider required');return state}
