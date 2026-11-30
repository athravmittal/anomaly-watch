import type {ReactNode} from 'react';
import type {Status} from '../types';
import {AlertCircle,ChevronLeft,ChevronRight,LoaderCircle} from 'lucide-react';
export function Badge({status}:{status:Status|string}){return <span className={'badge '+status.toLowerCase().replaceAll(' ','-')}>{status.charAt(0)+status.slice(1).toLowerCase()}</span>}
export const scoreColor=(value:number|null)=>value===null?'muted':value>=.85?'critical':value>=.72?'warning':'teal';
export const date=(value:string)=>new Date(value).toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'});
export const dateTime=(value:string)=>new Date(value).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',timeZone:'UTC'})+' UTC';
export function Heading({title,subtitle,children}:{title:string;subtitle:string;children?:ReactNode}){return <header className="page-heading"><div><div className="eyebrow">ANALYST DASHBOARD</div><h1>{title}</h1><p>{subtitle}</p></div>{children}</header>}
export function ErrorBox({message,retry}:{message:string;retry?:()=>void}){return <div className="error-box" role="alert"><AlertCircle size={18}/><span>{message}</span>{retry&&<button onClick={retry}>Retry</button>}</div>}
export function Loading(){return <div className="empty"><LoaderCircle className="spin" size={22}/> Loading records…</div>}
export function Empty({children}:{children:ReactNode}){return <div className="empty">{children}</div>}
export function Pagination({page,total,size,onChange}:{page:number;total:number;size:number;onChange:(page:number)=>void}){const pages=Math.max(1,Math.ceil(total/size));return <div className="pagination"><span>{total.toLocaleString()} records · Page {Math.min(page+1,pages)} of {pages}</span><div><button aria-label="Previous page" disabled={page===0} onClick={()=>onChange(page-1)}><ChevronLeft size={16}/></button><button aria-label="Next page" disabled={page+1>=pages} onClick={()=>onChange(page+1)}><ChevronRight size={16}/></button></div></div>}
