import {useCallback,useEffect,useRef,useState} from 'react';
import {api} from '../services/api';
import {useApp} from '../context/AppContext';
export function useData<T>(path:string|null,interval=0){
 const {revision}=useApp();const [data,setData]=useState<T|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(true);const latest=useRef(0);
 const reload=useCallback(async()=>{const id=++latest.current;if(!path){setLoading(false);return}try{const value=await api<T>(path);if(id===latest.current){setData(value);setError('')}}catch(e){if(id===latest.current)setError((e as Error).message)}finally{if(id===latest.current)setLoading(false)}},[path]);
 useEffect(()=>{setLoading(true);void reload();const timer=interval?setInterval(reload,interval):undefined;return()=>{latest.current++;if(timer)clearInterval(timer)}},[reload,revision,interval]);
 return {data,error,loading,reload};
}
