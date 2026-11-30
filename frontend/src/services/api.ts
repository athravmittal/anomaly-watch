export class ApiError extends Error {status:number;constructor(status:number,message:string){super(message);this.status=status}}
export async function api<T>(path:string,options:RequestInit={}):Promise<T>{
 const multipart=options.body instanceof FormData;
 const response=await fetch('/api/v1'+path,{credentials:'include',...options,headers:{'X-Requested-With':'AnomalyWatch',...(!multipart&&options.body?{'Content-Type':'application/json'}:{}),...options.headers}});
 const text=await response.text();let data;try{data=text?JSON.parse(text):{};}catch{data={message:'The server returned an unreadable response'}}
 if(!response.ok){if(response.status===401&&!path.startsWith('/auth/'))window.dispatchEvent(new Event('aw:unauthorized'));throw new ApiError(response.status,data.message||data.detail||`Request failed (${response.status})`)}return data as T;
}
export const params=(values:Record<string,string|number|undefined>)=>{const q=new URLSearchParams();Object.entries(values).forEach(([k,v])=>{if(v!==undefined&&v!=='')q.set(k,String(v))});return '?'+q.toString()};
