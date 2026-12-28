import React from 'react'
import {afterEach,expect,test,vi} from 'vitest'
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react'
import {Context,load} from '../src/data'
import Companion from '../src/features/companion/Companion'

vi.mock('../src/data',async importOriginal=>({...await importOriginal<object>(),load:vi.fn()}))
const prefs={version:1,theme:'scroll',serious:false,remember:false,shortcut:'i',model:''}
const show=(cid:string)=><Context.Provider value={{cid,manifest:{snapshot_id:'DEMO'},summary:{character:{id:cid,name:cid,edition:'classic'}}}}><Companion key={cid} page="locations" group=""/></Context.Provider>
afterEach(()=>{cleanup();vi.clearAllMocks();vi.unstubAllGlobals()})

test('DEMO late reply is discarded on character change and shortcuts do not change routes',async()=>{
 vi.stubGlobal('ResizeObserver',class {observe(){} disconnect(){}})
 const initial=location.hash
 let done=()=>{}
 vi.mocked(load).mockImplementation(async(url,_,body)=>{
   if(url==='companion/state')return {prefs,packs:[],history:[]}
   if(url==='companion/ask')return new Promise(resolve=>{done=()=>resolve({version:1,request:body.request,answer:'private DEMO1'})})
 })
 const {rerender}=render(show('DEMO1'))
 fireEvent.keyDown(window,{altKey:true,shiftKey:true,key:'I'})
 const example=await screen.findByText('What are my active quests?')
 await waitFor(()=>expect(example.hasAttribute('disabled')).toBe(false))
 fireEvent.click(example)
 await screen.findByText('Cancel')
 rerender(show('DEMO2'))
 done()
 fireEvent.click(await screen.findByLabelText('Open The Elder Scroll'))
 await screen.findByText(/DEMO2/)
 expect(screen.queryByText(/private DEMO1/)).toBeNull()
 expect(vi.mocked(load).mock.calls.some(x=>x[0]==='companion/cancel'&&x[2].cid==='DEMO1')).toBe(true)
 fireEvent.keyDown(window,{key:'Escape'})
 expect(screen.getByLabelText('Open The Elder Scroll')).toBeTruthy()
 expect(location.hash).toBe(initial)
})
