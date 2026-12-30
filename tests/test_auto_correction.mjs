import {test} from 'node:test';
import assert from 'node:assert/strict';
import {correctDraft, loadOptions} from '../src/subtitleCorrection.ts';

const options = loadOptions();
const words = [{word:'Winda', start:0, end:.4}, {word:'ges', start:.5,end:.8}];
const draft = {words, original:words, warnings:[], engine:'test'};

test('defaults and timing, including cached no-op', async () => {
  assert.equal(Object.values(options).filter(Boolean).length,7);
  let calls=0;
  const send=async payload=>{calls++;return {words:payload.words}};
  const first=await correctDraft(draft,'',options,send);
  const second=await correctDraft(first.draft,'',options,send);
  assert.equal(calls,1);
  assert.equal(second.status,'Cache');
  await correctDraft(first.draft,'',{...options,mixed:false},send);
  await correctDraft(first.draft,'',{...options,cache:false},send);
  await correctDraft(first.draft,'NPC',options,send);
  assert.equal(calls,4);
});
test('manual edits in old and new drafts stay locked', async () => {
  for(const manual of [undefined,true]) {
    const edited={...draft,words:[{...words[0],word:'Brando',manual},words[1]]};
    const response=await correctDraft(edited,'',options,async request=>{
      assert.deepEqual(request.locked,[0]);
      return {words:['Windah','Ges']};
    });
    assert.deepEqual(response.draft.words.map(w=>w.word),['Brando','Ges']);
    assert.deepEqual(response.draft.words.map(w=>w.start),[0,.5]);
  }
});
test('silence and fully locked text skip the API, malformed answers rejected',async()=>{
  await correctDraft({...draft,words:[]},'',options,assert.fail);
  await correctDraft({...draft,words:words.map(w=>({...w,manual:true}))},'',options,assert.fail);
  await assert.rejects(correctDraft(draft,'',options,async()=>({words:['one']})));
});
