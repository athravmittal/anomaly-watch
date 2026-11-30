export type Architecture='lstm'|'transformer'|'hybrid';
export type Status='PENDING'|'CONFIRMED'|'DISMISSED';
export interface User {id:string;username:string;displayName:string;roles:string[];enabled:boolean}
export interface Event {timestamp:string;type:string;resource:string;description:string;importance?:number;attention?:number|null;metadata?:Record<string,unknown>}
export interface Session {id:string;userId:string;department:string;startedAt:string;endedAt:string;score:number|null;status:Status;topSignal:string|null;explanation:string|null;architecture:Architecture;versionId:string;datasetId:string;mode?:string;events?:Event[];featureContributions?:{feature:string;error:number}[]}
export interface Page<T> {items:T[];total:number;page?:number;size?:number}
export interface Metrics {status:string;sampleCount:number;f1:number|null;fpr:number|null;precision?:number;recall?:number;rocAuc?:number|null;prAuc?:number|null;trainingSeconds:number;inferenceMs:number;trainingLoss:number[];threshold:number;confusionMatrix?:{tn:number;fp:number;fn:number;tp:number};prCurve?:{precision:number;recall:number}[]}
export interface Model {id?:string;architecture:Architecture;name:string;status:string;mode?:string;datasetId?:string;trainedAt?:string;metrics?:Metrics;config?:Record<string,unknown>;split?:Record<string,unknown>}
export interface Job {id:string;status:string;progress:number;detail:string;kind:string;result?:Record<string,unknown>}
export const modelNames:Record<Architecture,string>={lstm:'LSTM / GRU Autoencoder',transformer:'Transformer Autoencoder',hybrid:'Hybrid LSTM + Attention'};
