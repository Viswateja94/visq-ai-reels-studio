import {makeScene2D,Txt} from '@motion-canvas/2d';
import {createRef,all,waitFor} from '@motion-canvas/core';
export default makeScene2D(function* (view){
 view.fill('#091622');
 const name=createRef<Txt>();
 view.add(new Txt({ref:name,text:'VISQ',fill:'#efc38a',fontSize:160,fontWeight:700,y:80,opacity:0}));
 yield* all(name().opacity(1,.55),name().y(0,.7));
 yield* waitFor(1.9);
 yield* name().opacity(0,.4);
});
