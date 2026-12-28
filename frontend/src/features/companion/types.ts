import type {Theme} from './themes'
export type Prefs={version:1,theme:Theme,serious:boolean,remember:boolean,shortcut:string,model:string,mode?:string,resource?:string,device?:string,context_size?:number}
export type Context={version:1,request:string,conversation:string,cid:string,edition:'classic',snapshot:string,save:string,route:string,selected:string,world:string,cell:string,hints:boolean,disclosure?:string,phase2?:boolean,phase3?:boolean}
export type Fact={field:string,value:string|number|boolean|null,unit:string,record:string,source:string,timestamp:string,verified:boolean,available:boolean}
export type Evidence={id:string,title:string,revision:string,section:string,provenance:string,target:string}
export type Result={version:1,request:string,answer:string,cards?:{kind:string,subject:string,title:string,detail:string,source:string}[],scope?:string,persona?:string,diagnostic?:string,selected_mode?:string,kind?:string,basis?:string,metrics?:Record<string,number>,comparison?:Record<string,string>[],topic:string,mode:string,steps:string[],missing:string[],warnings:string[],evidence:Evidence[],facts:Fact[],actions:{label:string,target:string}[],suggestions:string[]}
export type Message={q:string,r:Result}
