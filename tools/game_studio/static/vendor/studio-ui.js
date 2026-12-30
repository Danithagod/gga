(()=>{var y=(t,e,i)=>()=>{if(i)throw i[0];try{return t&&(e=t(t=0)),e}catch(o){throw i=[o],o}};var Tp=(t,e)=>()=>{try{return e||t((e={exports:{}}).exports,e),e.exports}catch(i){throw e=0,i}};var Jn,tr,ks,Dl,rn,Fl,Y,Bl,Cs,Ss=y(()=>{Jn=globalThis,tr=Jn.ShadowRoot&&(Jn.ShadyCSS===void 0||Jn.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,ks=Symbol(),Dl=new WeakMap,rn=class{constructor(e,i,o){if(this._$cssResult$=!0,o!==ks)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=i}get styleSheet(){let e=this.o,i=this.t;if(tr&&e===void 0){let o=i!==void 0&&i.length===1;o&&(e=Dl.get(i)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),o&&Dl.set(i,e))}return e}toString(){return this.cssText}},Fl=t=>new rn(typeof t=="string"?t:t+"",void 0,ks),Y=(t,...e)=>{let i=t.length===1?t[0]:e.reduce((o,n,r)=>o+(s=>{if(s._$cssResult$===!0)return s.cssText;if(typeof s=="number")return s;throw Error("Value passed to 'css' function must be a 'css' function result: "+s+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(n)+t[r+1],t[0]);return new rn(i,t,ks)},Bl=(t,e)=>{if(tr)t.adoptedStyleSheets=e.map(i=>i instanceof CSSStyleSheet?i:i.styleSheet);else for(let i of e){let o=document.createElement("style"),n=Jn.litNonce;n!==void 0&&o.setAttribute("nonce",n),o.textContent=i.cssText,t.appendChild(o)}},Cs=tr?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let i="";for(let o of e.cssRules)i+=o.cssText;return Fl(i)})(t):t});var zp,$p,Ip,Rp,Op,Mp,er,Nl,Pp,Dp,sn,an,ir,ql,xi,ln=y(()=>{Ss();Ss();({is:zp,defineProperty:$p,getOwnPropertyDescriptor:Ip,getOwnPropertyNames:Rp,getOwnPropertySymbols:Op,getPrototypeOf:Mp}=Object),er=globalThis,Nl=er.trustedTypes,Pp=Nl?Nl.emptyScript:"",Dp=er.reactiveElementPolyfillSupport,sn=(t,e)=>t,an={toAttribute(t,e){switch(e){case Boolean:t=t?Pp:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let i=t;switch(e){case Boolean:i=t!==null;break;case Number:i=t===null?null:Number(t);break;case Object:case Array:try{i=JSON.parse(t)}catch{i=null}}return i}},ir=(t,e)=>!zp(t,e),ql={attribute:!0,type:String,converter:an,reflect:!1,useDefault:!1,hasChanged:ir};Symbol.metadata??=Symbol("metadata"),er.litPropertyMetadata??=new WeakMap;xi=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,i=ql){if(i.state&&(i.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((i=Object.create(i)).wrapped=!0),this.elementProperties.set(e,i),!i.noAccessor){let o=Symbol(),n=this.getPropertyDescriptor(e,o,i);n!==void 0&&$p(this.prototype,e,n)}}static getPropertyDescriptor(e,i,o){let{get:n,set:r}=Ip(this.prototype,e)??{get(){return this[i]},set(s){this[i]=s}};return{get:n,set(s){let a=n?.call(this);r?.call(this,s),this.requestUpdate(e,a,o)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??ql}static _$Ei(){if(this.hasOwnProperty(sn("elementProperties")))return;let e=Mp(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(sn("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(sn("properties"))){let i=this.properties,o=[...Rp(i),...Op(i)];for(let n of o)this.createProperty(n,i[n])}let e=this[Symbol.metadata];if(e!==null){let i=litPropertyMetadata.get(e);if(i!==void 0)for(let[o,n]of i)this.elementProperties.set(o,n)}this._$Eh=new Map;for(let[i,o]of this.elementProperties){let n=this._$Eu(i,o);n!==void 0&&this._$Eh.set(n,i)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let i=[];if(Array.isArray(e)){let o=new Set(e.flat(1/0).reverse());for(let n of o)i.unshift(Cs(n))}else e!==void 0&&i.push(Cs(e));return i}static _$Eu(e,i){let o=i.attribute;return o===!1?void 0:typeof o=="string"?o:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,i=this.constructor.elementProperties;for(let o of i.keys())this.hasOwnProperty(o)&&(e.set(o,this[o]),delete this[o]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Bl(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,i,o){this._$AK(e,o)}_$ET(e,i){let o=this.constructor.elementProperties.get(e),n=this.constructor._$Eu(e,o);if(n!==void 0&&o.reflect===!0){let r=(o.converter?.toAttribute!==void 0?o.converter:an).toAttribute(i,o.type);this._$Em=e,r==null?this.removeAttribute(n):this.setAttribute(n,r),this._$Em=null}}_$AK(e,i){let o=this.constructor,n=o._$Eh.get(e);if(n!==void 0&&this._$Em!==n){let r=o.getPropertyOptions(n),s=typeof r.converter=="function"?{fromAttribute:r.converter}:r.converter?.fromAttribute!==void 0?r.converter:an;this._$Em=n;let a=s.fromAttribute(i,r.type);this[n]=a??this._$Ej?.get(n)??a,this._$Em=null}}requestUpdate(e,i,o,n=!1,r){if(e!==void 0){let s=this.constructor;if(n===!1&&(r=this[e]),o??=s.getPropertyOptions(e),!((o.hasChanged??ir)(r,i)||o.useDefault&&o.reflect&&r===this._$Ej?.get(e)&&!this.hasAttribute(s._$Eu(e,o))))return;this.C(e,i,o)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,i,{useDefault:o,reflect:n,wrapped:r},s){o&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,s??i??this[e]),r!==!0||s!==void 0)||(this._$AL.has(e)||(this.hasUpdated||o||(i=void 0),this._$AL.set(e,i)),n===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(i){Promise.reject(i)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[n,r]of this._$Ep)this[n]=r;this._$Ep=void 0}let o=this.constructor.elementProperties;if(o.size>0)for(let[n,r]of o){let{wrapped:s}=r,a=this[n];s!==!0||this._$AL.has(n)||a===void 0||this.C(n,void 0,r,a)}}let e=!1,i=this._$AL;try{e=this.shouldUpdate(i),e?(this.willUpdate(i),this._$EO?.forEach(o=>o.hostUpdate?.()),this.update(i)):this._$EM()}catch(o){throw e=!1,this._$EM(),o}e&&this._$AE(i)}willUpdate(e){}_$AE(e){this._$EO?.forEach(i=>i.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(i=>this._$ET(i,this[i])),this._$EM()}updated(e){}firstUpdated(e){}};xi.elementStyles=[],xi.shadowRootOptions={mode:"open"},xi[sn("elementProperties")]=new Map,xi[sn("finalized")]=new Map,Dp?.({ReactiveElement:xi}),(er.reactiveElementVersions??=[]).push("2.1.2")});function Jl(t,e){if(!Ts(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return Hl!==void 0?Hl.createHTML(e):e}function oo(t,e,i=t,o){if(e===Yt)return e;let n=o!==void 0?i._$Co?.[o]:i._$Cl,r=dn(e)?void 0:e._$litDirective$;return n?.constructor!==r&&(n?._$AO?.(!1),r===void 0?n=void 0:(n=new r(t),n._$AT(t,i,o)),o!==void 0?(i._$Co??=[])[o]=n:i._$Cl=n),n!==void 0&&(e=oo(t,n._$AS(t,e.values),n,o)),e}var As,Ul,or,Hl,Es,ki,_s,Fp,io,hn,dn,Ts,Kl,Ls,cn,Wl,Vl,to,jl,Yl,Zl,zs,P,Gl,Ql,Yt,wt,Xl,eo,tc,un,nr,Mo,no,rr,sr,ar,lr,ec,Bp,ic,ti=y(()=>{As=globalThis,Ul=t=>t,or=As.trustedTypes,Hl=or?or.createPolicy("lit-html",{createHTML:t=>t}):void 0,Es="$lit$",ki=`lit$${Math.random().toFixed(9).slice(2)}$`,_s="?"+ki,Fp=`<${_s}>`,io=document,hn=()=>io.createComment(""),dn=t=>t===null||typeof t!="object"&&typeof t!="function",Ts=Array.isArray,Kl=t=>Ts(t)||typeof t?.[Symbol.iterator]=="function",Ls=`[ 	
\f\r]`,cn=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,Wl=/-->/g,Vl=/>/g,to=RegExp(`>|${Ls}(?:([^\\s"'>=/]+)(${Ls}*=${Ls}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),jl=/'/g,Yl=/"/g,Zl=/^(?:script|style|textarea|title)$/i,zs=t=>(e,...i)=>({_$litType$:t,strings:e,values:i}),P=zs(1),Gl=zs(2),Ql=zs(3),Yt=Symbol.for("lit-noChange"),wt=Symbol.for("lit-nothing"),Xl=new WeakMap,eo=io.createTreeWalker(io,129);tc=(t,e)=>{let i=t.length-1,o=[],n,r=e===2?"<svg>":e===3?"<math>":"",s=cn;for(let a=0;a<i;a++){let l=t[a],h,d,p=-1,b=0;for(;b<l.length&&(s.lastIndex=b,d=s.exec(l),d!==null);)b=s.lastIndex,s===cn?d[1]==="!--"?s=Wl:d[1]!==void 0?s=Vl:d[2]!==void 0?(Zl.test(d[2])&&(n=RegExp("</"+d[2],"g")),s=to):d[3]!==void 0&&(s=to):s===to?d[0]===">"?(s=n??cn,p=-1):d[1]===void 0?p=-2:(p=s.lastIndex-d[2].length,h=d[1],s=d[3]===void 0?to:d[3]==='"'?Yl:jl):s===Yl||s===jl?s=to:s===Wl||s===Vl?s=cn:(s=to,n=void 0);let w=s===to&&t[a+1].startsWith("/>")?" ":"";r+=s===cn?l+Fp:p>=0?(o.push(h),l.slice(0,p)+Es+l.slice(p)+ki+w):l+ki+(p===-2?a:w)}return[Jl(t,r+(t[i]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),o]},un=class t{constructor({strings:e,_$litType$:i},o){let n;this.parts=[];let r=0,s=0,a=e.length-1,l=this.parts,[h,d]=tc(e,i);if(this.el=t.createElement(h,o),eo.currentNode=this.el.content,i===2||i===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(n=eo.nextNode())!==null&&l.length<a;){if(n.nodeType===1){if(n.hasAttributes())for(let p of n.getAttributeNames())if(p.endsWith(Es)){let b=d[s++],w=n.getAttribute(p).split(ki),v=/([.?@])?(.*)/.exec(b);l.push({type:1,index:r,name:v[2],strings:w,ctor:v[1]==="."?rr:v[1]==="?"?sr:v[1]==="@"?ar:no}),n.removeAttribute(p)}else p.startsWith(ki)&&(l.push({type:6,index:r}),n.removeAttribute(p));if(Zl.test(n.tagName)){let p=n.textContent.split(ki),b=p.length-1;if(b>0){n.textContent=or?or.emptyScript:"";for(let w=0;w<b;w++)n.append(p[w],hn()),eo.nextNode(),l.push({type:2,index:++r});n.append(p[b],hn())}}}else if(n.nodeType===8)if(n.data===_s)l.push({type:2,index:r});else{let p=-1;for(;(p=n.data.indexOf(ki,p+1))!==-1;)l.push({type:7,index:r}),p+=ki.length-1}r++}}static createElement(e,i){let o=io.createElement("template");return o.innerHTML=e,o}};nr=class{constructor(e,i){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=i}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:i},parts:o}=this._$AD,n=(e?.creationScope??io).importNode(i,!0);eo.currentNode=n;let r=eo.nextNode(),s=0,a=0,l=o[0];for(;l!==void 0;){if(s===l.index){let h;l.type===2?h=new Mo(r,r.nextSibling,this,e):l.type===1?h=new l.ctor(r,l.name,l.strings,this,e):l.type===6&&(h=new lr(r,this,e)),this._$AV.push(h),l=o[++a]}s!==l?.index&&(r=eo.nextNode(),s++)}return eo.currentNode=io,n}p(e){let i=0;for(let o of this._$AV)o!==void 0&&(o.strings!==void 0?(o._$AI(e,o,i),i+=o.strings.length-2):o._$AI(e[i])),i++}},Mo=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,i,o,n){this.type=2,this._$AH=wt,this._$AN=void 0,this._$AA=e,this._$AB=i,this._$AM=o,this.options=n,this._$Cv=n?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,i=this._$AM;return i!==void 0&&e?.nodeType===11&&(e=i.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,i=this){e=oo(this,e,i),dn(e)?e===wt||e==null||e===""?(this._$AH!==wt&&this._$AR(),this._$AH=wt):e!==this._$AH&&e!==Yt&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Kl(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==wt&&dn(this._$AH)?this._$AA.nextSibling.data=e:this.T(io.createTextNode(e)),this._$AH=e}$(e){let{values:i,_$litType$:o}=e,n=typeof o=="number"?this._$AC(e):(o.el===void 0&&(o.el=un.createElement(Jl(o.h,o.h[0]),this.options)),o);if(this._$AH?._$AD===n)this._$AH.p(i);else{let r=new nr(n,this),s=r.u(this.options);r.p(i),this.T(s),this._$AH=r}}_$AC(e){let i=Xl.get(e.strings);return i===void 0&&Xl.set(e.strings,i=new un(e)),i}k(e){Ts(this._$AH)||(this._$AH=[],this._$AR());let i=this._$AH,o,n=0;for(let r of e)n===i.length?i.push(o=new t(this.O(hn()),this.O(hn()),this,this.options)):o=i[n],o._$AI(r),n++;n<i.length&&(this._$AR(o&&o._$AB.nextSibling,n),i.length=n)}_$AR(e=this._$AA.nextSibling,i){for(this._$AP?.(!1,!0,i);e!==this._$AB;){let o=Ul(e).nextSibling;Ul(e).remove(),e=o}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},no=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,i,o,n,r){this.type=1,this._$AH=wt,this._$AN=void 0,this.element=e,this.name=i,this._$AM=n,this.options=r,o.length>2||o[0]!==""||o[1]!==""?(this._$AH=Array(o.length-1).fill(new String),this.strings=o):this._$AH=wt}_$AI(e,i=this,o,n){let r=this.strings,s=!1;if(r===void 0)e=oo(this,e,i,0),s=!dn(e)||e!==this._$AH&&e!==Yt,s&&(this._$AH=e);else{let a=e,l,h;for(e=r[0],l=0;l<r.length-1;l++)h=oo(this,a[o+l],i,l),h===Yt&&(h=this._$AH[l]),s||=!dn(h)||h!==this._$AH[l],h===wt?e=wt:e!==wt&&(e+=(h??"")+r[l+1]),this._$AH[l]=h}s&&!n&&this.j(e)}j(e){e===wt?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},rr=class extends no{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===wt?void 0:e}},sr=class extends no{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==wt)}},ar=class extends no{constructor(e,i,o,n,r){super(e,i,o,n,r),this.type=5}_$AI(e,i=this){if((e=oo(this,e,i,0)??wt)===Yt)return;let o=this._$AH,n=e===wt&&o!==wt||e.capture!==o.capture||e.once!==o.once||e.passive!==o.passive,r=e!==wt&&(o===wt||n);n&&this.element.removeEventListener(this.name,this,o),r&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},lr=class{constructor(e,i,o){this.element=e,this.type=6,this._$AN=void 0,this._$AM=i,this.options=o}get _$AU(){return this._$AM._$AU}_$AI(e){oo(this,e)}},ec={M:Es,P:ki,A:_s,C:1,L:tc,R:nr,D:Kl,V:oo,I:Mo,H:no,N:sr,U:ar,B:rr,F:lr},Bp=As.litHtmlPolyfillSupport;Bp?.(un,Mo),(As.litHtmlVersions??=[]).push("3.3.3");ic=(t,e,i)=>{let o=i?.renderBefore??e,n=o._$litPart$;if(n===void 0){let r=i?.renderBefore??null;o._$litPart$=n=new Mo(e.insertBefore(hn(),r),r,void 0,i??{})}return n._$AI(t),n}});var $s,Bi,Np,oc=y(()=>{ln();ln();ti();ti();$s=globalThis,Bi=class extends xi{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let i=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=ic(i,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return Yt}};Bi._$litElement$=!0,Bi.finalized=!0,$s.litElementHydrateSupport?.({LitElement:Bi});Np=$s.litElementPolyfillSupport;Np?.({LitElement:Bi});($s.litElementVersions??=[]).push("4.2.2")});var nc=y(()=>{});var K=y(()=>{ln();ti();oc();nc()});var rc,Is=y(()=>{K();rc=class{constructor(t,e){this.element=t,this.callback=e}start(...t){if(!!1){this.observer??(this.observer=new ResizeObserver(()=>this.check())),this.observer.observe(this.element);for(let e of t)this.observer.observe(e);this.initialCheckHandle??(this.initialCheckHandle=requestAnimationFrame(()=>{this.initialCheckHandle=void 0,this.check()}))}}stop(){this.initialCheckHandle!==void 0&&(cancelAnimationFrame(this.initialCheckHandle),this.initialCheckHandle=void 0),this.observer?.disconnect()}check(){this.callback(this.element.getClientRects().length>0)}}});function qp(t,e){return{top:Math.round(t.getBoundingClientRect().top-e.getBoundingClientRect().top),left:Math.round(t.getBoundingClientRect().left-e.getBoundingClientRect().left)}}function sc(t,e){let i=e.getBoundingClientRect();return t.clientX>=i.left&&t.clientX<=i.right&&t.clientY>=i.top&&t.clientY<=i.bottom}function Up(){let t=document.documentElement.clientWidth;return Math.abs(window.innerWidth-t)}function Hp(){let t=Number(getComputedStyle(document.body).paddingRight.replace(/px/,""));return isNaN(t)||!t?0:t}function ro(t){if(Rs.add(t),!document.documentElement.classList.contains("wa-scroll-lock")){let e=Up()+Hp(),i=getComputedStyle(document.documentElement).scrollbarGutter,o=i;(!o||o==="auto")&&(o="stable"),e<2&&(o=i||""),document.documentElement.style.setProperty("--wa-scroll-lock-gutter",o),document.documentElement.classList.add("wa-scroll-lock"),document.documentElement.style.setProperty("--wa-scroll-lock-size",`${e}px`)}}function so(t){Rs.delete(t),Rs.size===0&&(document.documentElement.classList.remove("wa-scroll-lock"),document.documentElement.style.removeProperty("--wa-scroll-lock-size"))}function Os(t,e,i="vertical",o="smooth"){let n=qp(t,e),r=n.top+e.scrollTop,s=n.left+e.scrollLeft,a=e.scrollLeft,l=e.scrollLeft+e.offsetWidth,h=e.scrollTop,d=e.scrollTop+e.offsetHeight;(i==="horizontal"||i==="both")&&(s<a?e.scrollTo({left:s,behavior:o}):s+t.clientWidth>l&&e.scrollTo({left:s-e.offsetWidth+t.clientWidth,behavior:o})),(i==="vertical"||i==="both")&&(r<h?e.scrollTo({top:r,behavior:o}):r+t.clientHeight>d&&e.scrollTo({top:r-e.offsetHeight+t.clientHeight,behavior:o}))}var Rs,ao=y(()=>{Rs=new Set});function cr(t){return t.split(" ").map(e=>e.trim()).filter(e=>e!=="")}var pn=y(()=>{});var ac,Ms=y(()=>{K();ac=Y`
  :host {
    --width: 31rem;
    --spacing: var(--wa-space-l);
    --backdrop-color: var(--wa-color-overlay-modal);
    --backdrop-filter: none;
    --show-duration: var(--wa-transition-normal);
    --hide-duration: var(--wa-transition-normal);

    display: none;
  }

  :host([open]) {
    display: block;
  }

  .dialog {
    display: flex;
    flex-direction: column;
    top: 0;
    right: 0;
    bottom: 0;
    left: 0;
    width: var(--width);
    max-width: calc(100% - var(--wa-space-2xl));
    max-height: calc(100% - var(--wa-space-2xl));
    color: inherit;
    background-color: var(--wa-color-surface-raised);
    border-radius: var(--wa-panel-border-radius);
    border: none;
    box-shadow: var(--wa-shadow-l);
    padding: 0;
    margin: auto;

    &.show {
      animation: show-dialog var(--show-duration) ease;

      &::backdrop {
        animation: show-backdrop var(--show-duration, 200ms) ease;
      }
    }

    &.hide {
      animation: show-dialog var(--hide-duration) ease reverse;

      &::backdrop {
        animation: show-backdrop var(--hide-duration, 200ms) ease reverse;
      }
    }

    &.pulse {
      animation: pulse 250ms ease;
    }
  }

  .dialog:focus {
    outline: none;
  }

  /* Ensure there's enough vertical padding for phones that don't update vh when chrome appears (e.g. iPhone) */
  @media screen and (max-width: 420px) {
    .dialog {
      max-height: 80vh;
    }
  }

  .open {
    display: flex;
    opacity: 1;
  }

  .header {
    flex: 0 0 auto;
    display: flex;
    flex-wrap: nowrap;

    padding-inline-start: var(--spacing);
    padding-block-end: 0;

    /* Subtract the close button's padding so that the X is visually aligned with the edges of the dialog content */
    padding-inline-end: calc(var(--spacing) - var(--wa-form-control-padding-block));
    padding-block-start: calc(var(--spacing) - var(--wa-form-control-padding-block));
  }

  .title {
    align-self: center;
    flex: 1 1 auto;
    font-family: inherit;
    font-size: var(--wa-font-size-l);
    font-weight: var(--wa-font-weight-heading);
    line-height: var(--wa-line-height-condensed);
    margin: 0;
  }

  .header-actions {
    align-self: start;
    display: flex;
    flex-shrink: 0;
    flex-wrap: wrap;
    justify-content: end;
    gap: var(--wa-space-2xs);
    padding-inline-start: var(--spacing);
  }

  .header-actions wa-button,
  .header-actions ::slotted(wa-button) {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
  }

  .body {
    flex: 1 1 auto;
    display: block;
    padding: var(--spacing);
    overflow: auto;
    -webkit-overflow-scrolling: touch;

    &:focus {
      outline: none;
    }

    &:focus-visible {
      outline: var(--wa-focus-ring);
      outline-offset: var(--wa-focus-ring-offset);
    }
  }

  .footer {
    flex: 0 0 auto;
    display: flex;
    flex-wrap: wrap;
    gap: var(--wa-space-xs);
    justify-content: end;
    padding: var(--spacing);
    padding-block-start: 0;
  }

  .footer ::slotted(wa-button:not(:first-of-type)) {
    margin-inline-start: var(--wa-spacing-xs);
  }

  .dialog::backdrop {
    /*
      NOTE: the ::backdrop element doesn't inherit properly in Safari yet, but it will in 17.4! At that time, we can
      remove the fallback values here.
    */
    background-color: var(--backdrop-color, rgb(0 0 0 / 0.25));
    backdrop-filter: var(--backdrop-filter);
  }

  @keyframes pulse {
    0% {
      scale: 1;
    }
    50% {
      scale: 1.02;
    }
    100% {
      scale: 1;
    }
  }

  @keyframes show-dialog {
    from {
      opacity: 0;
      scale: 0.8;
    }
    to {
      opacity: 1;
      scale: 1;
    }
  }

  @keyframes show-backdrop {
    from {
      opacity: 0;
    }
    to {
      opacity: 1;
    }
  }

  @media (forced-colors: active) {
    .dialog {
      border: solid 1px white;
    }
  }
`});var Me,ge=y(()=>{Me=class extends Event{constructor(){super("wa-show",{bubbles:!0,cancelable:!0,composed:!0})}}});var Pe,be=y(()=>{Pe=class extends Event{constructor(t,{cancelable:e=!0}={}){super("wa-hide",{bubbles:!0,cancelable:e,composed:!0}),this.detail=t}}});var De,we=y(()=>{De=class extends Event{constructor(){super("wa-after-hide",{bubbles:!0,cancelable:!1,composed:!0})}}});var Fe,ve=y(()=>{Fe=class extends Event{constructor(){super("wa-after-show",{bubbles:!0,cancelable:!1,composed:!0})}}});function pi(t){ye(t),lo.push(t)}function ye(t){for(let e=lo.length-1;e>=0;e--)if(lo[e]===t){lo.splice(e,1);break}}function Be(t){return lo.length>0&&lo[lo.length-1]===t}var lo,ei=y(()=>{lo=[]});var Ne,xe=y(()=>{Ne=class{constructor(t,...e){this.slotNames=[],this.handleSlotChange=i=>{let o=i.target;(this.slotNames.includes("[default]")&&!o.name||o.name&&this.slotNames.includes(o.name))&&this.host.requestUpdate()},(this.host=t).addController(this),this.slotNames=e}hasDefaultSlot(){return this.host.childNodes?[...this.host.childNodes].some(t=>{if(t.nodeType===Node.TEXT_NODE&&t.textContent.trim()!=="")return!0;if(t.nodeType===Node.ELEMENT_NODE){let e=t;if(e.tagName.toLowerCase()==="wa-visually-hidden")return!1;if(!e.hasAttribute("slot"))return!0}return!1}):!1}hasNamedSlot(t){return this.host.querySelector?.(`:scope > [slot="${t}"]`)!==null}test(t,e){return e&&this.host.didSSR&&!this.host.hasUpdated?!!this.host[e]:t==="[default]"?this.hasDefaultSlot():this.hasNamedSlot(t)}hostConnected(){let t=this.host.shadowRoot;t&&"addEventListener"in t&&t.addEventListener("slotchange",this.handleSlotChange)}hostDisconnected(){let t=this.host.shadowRoot;t&&"removeEventListener"in t&&t.removeEventListener("slotchange",this.handleSlotChange)}}});async function Ni(t,e,i){return t.animate(e,i).finished.catch(()=>{})}async function Xt(t,e){t.getAnimations(),t.classList.add(e),await new Promise(o=>requestAnimationFrame(()=>o()));let i=[];for(let o of t.getAnimations())o instanceof CSSAnimation&&o.effect?.getComputedTiming().endTime!==1/0&&i.push(o.finished);await Promise.allSettled(i),t.classList.remove(e)}function lc(t){return t=t.toString().toLowerCase(),t.indexOf("ms")>-1?parseFloat(t)||0:t.indexOf("s")>-1?(parseFloat(t)||0)*1e3:parseFloat(t)||0}function Ee(){return window.matchMedia("(prefers-reduced-motion: reduce)").matches}var Jt=y(()=>{});function st(t,e){let i={waitUntilFirstUpdate:!1,...e};return(o,n)=>{let{update:r}=o,s=Array.isArray(t)?t:[t];o.update=function(a){s.forEach(l=>{let h=l;if(a.has(h)){let d=a.get(h),p=this[h];d!==p&&(!i.waitUntilFirstUpdate||this.hasUpdated)&&this[n](d,p)}}),r.call(this,a)}}}var It=y(()=>{});function mn(...t){t.map(e=>{let i=e.$code.toLowerCase();Po.has(i)?Po.set(i,Object.assign(Object.assign({},Po.get(i)),e)):Po.set(i,e),Ci||(Ci=e)}),hc()}function hc(){cc&&(Ds=document.documentElement.dir||"ltr",Fs=document.documentElement.lang||navigator.language),[...Ps.keys()].map(t=>{typeof t.requestUpdate=="function"&&t.requestUpdate()})}var Ps,Po,Ci,Ds,Fs,cc,hr,dr=y(()=>{Ps=new Set,Po=new Map,Ds="ltr",Fs="en",cc=typeof MutationObserver<"u"&&typeof document<"u"&&typeof document.documentElement<"u";if(cc){let t=new MutationObserver(hc);Ds=document.documentElement.dir||"ltr",Fs=document.documentElement.lang||navigator.language,t.observe(document.documentElement,{attributes:!0,attributeFilter:["dir","lang"]})}hr=class{constructor(e){this.host=e,this.host.addController(this)}hostConnected(){Ps.add(this.host)}hostDisconnected(){Ps.delete(this.host)}dir(){return`${this.host.dir||Ds}`.toLowerCase()}lang(){let e=`${this.host.lang||Fs}`.toLowerCase().replace(/_/g,"-");try{return new Intl.Locale(e),e}catch{return Ci?Ci.$code.toLowerCase():"en"}}getTranslationData(e){var i,o;let n;try{n=new Intl.Locale(e.replace(/_/g,"-"))}catch{return{locale:void 0,language:"",region:"",primary:void 0,secondary:void 0}}let r=n.language.toLowerCase(),s=(o=(i=n.region)===null||i===void 0?void 0:i.toLowerCase())!==null&&o!==void 0?o:"",a=Po.get(`${r}-${s}`),l=Po.get(r);return{locale:n,language:r,region:s,primary:a,secondary:l}}exists(e,i){var o;let{primary:n,secondary:r}=this.getTranslationData((o=i.lang)!==null&&o!==void 0?o:this.lang());return i=Object.assign({includeFallback:!1},i),!!(n&&n[e]||r&&r[e]||i.includeFallback&&Ci&&Ci[e])}term(e,...i){let{primary:o,secondary:n}=this.getTranslationData(this.lang()),r;if(o&&o[e])r=o[e];else if(n&&n[e])r=n[e];else if(Ci&&Ci[e])r=Ci[e];else return console.error(`No translation found for: ${String(e)}`),String(e);return typeof r=="function"?r(...i):r}date(e,i){return e=new Date(e),new Intl.DateTimeFormat(this.lang(),i).format(e)}number(e,i){return e=Number(e),isNaN(e)?"":new Intl.NumberFormat(this.lang(),i).format(e)}relativeTime(e,i,o){return new Intl.RelativeTimeFormat(this.lang(),o).format(e,i)}}});var dc,uc,ii=y(()=>{dr();dc={$code:"en",$name:"English",$dir:"ltr",alignCenter:"Align center",alignEnd:"Align end",alignJustify:"Justify",alignment:"Alignment",alignStart:"Align start",allTagsRemoved:"All tags removed",alternativeText:"Alternative text",am:"AM",apply:"Apply",autosizeColumn:"Autosize column",blockquote:"Blockquote",bold:"Bold",bulletList:"Bulleted list",caption:"Caption",captions:"Captions",carousel:"Carousel",cell:"Cell",chooseDate:"Choose date",chooseDecade:"Choose decade",chooseMonth:"Choose month",chooseTime:"Choose time",chooseYear:"Choose year",clearEntry:"Clear entry",clearFilter:"Clear filter",clearFormatting:"Clear formatting",clearSort:"Clear sort",close:"Close",closeCalendar:"Close calendar",closeTimeInput:"Close time picker",code:"Code",codeBlock:"Code block",collapseRow:"Collapse row",colorBlue:"Blue",colorGray:"Gray",colorGreen:"Green",colorOrange:"Orange",colorPink:"Pink",colorPurple:"Purple",colorRed:"Red",colorYellow:"Yellow",column:"Column",columnMenu:"Column options",columnMovedToPosition:(t,e,i)=>`${t} moved to position ${e} of ${i}`,columns:"Columns",compactPageXOfY:(t,e)=>`${t} of ${e}`,completed:"Completed",copied:"Copied",copy:"Copy",createOption:t=>`Create "${t}"`,currentlyPlaying:"currently playing",currentValue:"Current value",date:"Date",datePickerKeyboardHelp:"Use arrow keys to change values; press Alt+Down Arrow to open the calendar.",day:"Day",dayPeriod:"AM/PM",decrement:"Decrement",deleteColumn:"Delete column",deleteRow:"Delete row",deleteTable:"Delete table",deselectAllRows:"Deselect all rows",disabled:"Disabled",dropFileHere:"Drop file here or click to browse",dropFilesHere:"Drop files here or click to browse",editEmbed:"Edit embed",editImage:"Edit image",editLink:"Edit link",embed:"Embed",embedPlaceholder:"Paste a URL or embed code",embedRemoved:"Embed removed",embedUrl:"Embed URL",empty:"Empty",endDate:"End date",enterAtLeastNumCharacters:t=>`Enter at least ${t} characters`,enterFullscreen:"Enter fullscreen",enterUpToNumCharacters:t=>`Enter up to ${t} characters`,error:"Error",exitFullscreen:"Exit fullscreen",expandRow:"Expand row",filterByColumn:t=>`Filter by ${t}`,filterFrom:"From",filterMax:"Max",filterMin:"Min",filterTo:"To",firstPage:"First page",formatMenu:"More formatting",formatting:"Formatting",goToSlide:(t,e)=>`Go to slide ${t} of ${e}`,heading:"Heading",headingLevel:t=>`Heading ${t}`,hideColumn:"Hide column",hidePassword:"Hide password",highlight:"Highlight",highlightColor:"Highlight color",horizontalRule:"Horizontal rule",hour:"Hour",image:"Image",imageRemoved:"Image removed",imageUrl:"Image URL",incompleteDate:"Enter a valid date.",increment:"Increment",indent:"Indent",inlineWithText:"In line with text",insertColumnAfter:"Insert column after",insertColumnBefore:"Insert column before",insertEmbed:"Insert embed",insertImage:"Insert image",insertLink:"Insert link",insertRowAbove:"Insert row above",insertRowBelow:"Insert row below",insertTable:"Insert table",insertTableOfSize:(t,e)=>`Insert ${t} by ${e} table`,italic:"Italic",jumpBackwardX:t=>`Jump back ${t} pages`,jumpForwardX:t=>`Jump forward ${t} pages`,keyAlt:"Alt",keyCtrl:"Ctrl",keyShift:"Shift",lastPage:"Last page",lightbox:"Lightbox",link:"Link",linkRemoved:"Link removed",linkUrl:"Link URL",lists:"Lists",loading:"Loading",locked:"Locked",mediaLoadError:"Unable to load media",mergeCells:"Merge cells",minute:"Minute",month:"Month",moreOptions:"More Options",moveColumnAfter:"Move column after",moveColumnBefore:"Move column before",moveRowDown:"Move row down",moveRowUp:"Move row up",mute:"Mute",nextDecade:"Next decade",nextMonth:"Next month",nextPage:"Next page",nextSlide:"Next slide",nextVideo:"Next Video",nextYear:"Next year",noColor:"No color",noData:"No data",noOptions:"No options",noResults:"No matching results",noSuggestions:"No suggestions",notCompleted:"Not completed",now:"Now",numCharacters:t=>t===1?"1 character":`${t} characters`,numCharactersRemaining:t=>t===1?"1 character remaining":`${t} characters remaining`,numOptionsAvailable:t=>t===0?"No options available":t===1?"1 option available":`${t} options available`,numOptionsSelected:t=>t===0?"No options selected":t===1?"1 option selected":`${t} options selected`,numRowsCopied:t=>t===1?"1 row copied":`${t} rows copied`,numRowsSelected:t=>t===1?"1 row selected":`${t} rows selected`,openInNewTab:"Open in new tab",openLink:"Open link",optionPosition:(t,e,i)=>`${t}, ${e} of ${i}`,optionsLoadError:"Options could not be loaded",orderedList:"Numbered list",outdent:"Outdent",pageXOfY:(t,e)=>`Page ${t} of ${e}`,pagination:"Pagination",paragraph:"Paragraph",pasteAsPlainText:"Paste as plain text",pause:"Pause",pauseAnimation:"Pause animation",pictureInPicture:"Picture in picture",pinLeft:"Pin left",pinRight:"Pin right",play:"Play",playAnimation:"Play animation",playbackSpeed:"Playback speed",playlist:"Playlist",pm:"PM",previousDecade:"Previous decade",previousMonth:"Previous month",previousPage:"Previous page",previousSlide:"Previous slide",previousVideo:"Previous video",previousYear:"Previous year",progress:"Progress",rangeTooLong:t=>t===1?"Select a range no longer than 1 day":`Select a range no longer than ${t} days`,rangeTooShort:t=>t===1?"Select a range at least 1 day long":`Select a range at least ${t} days long`,readonly:"Read-only",redo:"Redo",remove:"Remove",removeLink:"Remove link",resetColumns:"Reset columns",resetColumnWidths:"Reset column widths",resize:"Resize",resizeColumn:"Resize column",row:"Row",rowsAndColumns:(t,e)=>`${t} rows, ${e} columns`,rowsPerPage:"Rows per page",scrollableRegion:"Scrollable region",scrollToEnd:"Scroll to end",scrollToStart:"Scroll to start",search:"Search",second:"Second",seek:"Seek",seekProgress:(t,e)=>`${t} of ${e}`,selectAColorFromTheScreen:"Select a color from the screen",selectAllRows:"Select all rows",selectCell:"Select cell",selectColumn:"Select column",selected:"Selected",selectedDateLabel:t=>`Selected: ${t}`,selectedRangeLabel:t=>`Selected range: ${t}`,selectGroup:"Select group",selectionCleared:"Selection cleared",selectRow:"Select row",selectTable:"Select table",showingNofMRows:(t,e)=>`Showing ${t} of ${e} rows`,showingXtoYofZ:(t,e,i)=>`${t}\u2013${e} of ${i}`,showPassword:"Show password",slideNum:t=>`Slide ${t}`,sortAscending:"Sort ascending",sortColumn:"Sort column",sortDescending:"Sort descending",splitCell:"Split cell",startDate:"Start date",steps:"Steps",stepXOfY:(t,e)=>`Step ${t} of ${e}`,strikethrough:"Strikethrough",subscript:"Subscript",suggestions:"Suggestions",suggestionsAvailable:t=>t===1?"1 suggestion available":`${t} suggestions available`,suggestionsLoadError:"Suggestions could not be loaded",superscript:"Superscript",tableInserted:"Table inserted",tableOptions:"Table options",tableSize:"Table size",tagAdded:t=>`${t} added`,tagAlreadyAdded:t=>`${t} is already added`,tagInputKeyboardHelp:"Press Backspace or Delete to remove this tag.",tagRemoved:t=>`${t} removed`,textColor:"Text color",textStyle:"Text style",time:"Time",timeInputKeyboardHelp:"Use arrow keys to change values; press Alt+Down Arrow to open the time picker.",title:"Title",today:"Today",toggleColorFormat:"Toggle color format",toggleHeaderColumn:"Header column",toggleHeaderRow:"Header row",tooFewTags:t=>t===1?"Add at least 1 tag":`Add at least ${t} tags`,tooManyTags:t=>t===1?"Add no more than 1 tag":`Add no more than ${t} tags`,underline:"Underline",undo:"Undo",unmute:"Unmute",unpin:"Unpin",unpinColumn:"Unpin column",url:"URL",videoPlayer:"Video player",volume:"Volume",wrapTextEnd:"Image at end, text wraps",wrapTextStart:"Image at start, text wraps",year:"Year",zoomIn:"Zoom in",zoomOut:"Zoom out"};mn(dc);uc=dc});var _t,Mt=y(()=>{ii();dr();dr();_t=class extends hr{lang(){return this.host.didSSR&&!this.host.hasUpdated?this.host.lang||"en":super.lang()}};mn(uc)});var Wp,Vp,pc,u,mc,fc,gc,bc,ut=y(()=>{Wp=Object.defineProperty,Vp=Object.getOwnPropertyDescriptor,pc=t=>{throw TypeError(t)},u=(t,e,i,o)=>{for(var n=o>1?void 0:o?Vp(e,i):e,r=t.length-1,s;r>=0;r--)(s=t[r])&&(n=(o?s(e,i,n):s(n))||n);return o&&n&&Wp(e,i,n),n},mc=(t,e,i)=>e.has(t)||pc("Cannot "+i),fc=(t,e,i)=>(mc(t,e,"read from private field"),i?i.call(t):e.get(t)),gc=(t,e,i)=>e.has(t)?pc("Cannot add the same private member more than once"):e instanceof WeakSet?e.add(t):e.set(t,i),bc=(t,e,i,o)=>(mc(t,e,"write to private field"),o?o.call(t,i):e.set(t,i),i)});var at,wc=y(()=>{at=t=>(e,i)=>{i!==void 0?i.addInitializer(()=>{customElements.define(t,e)}):customElements.define(t,e)}});function f(t){return(e,i)=>typeof i=="object"?Yp(t,e,i):((o,n,r)=>{let s=n.hasOwnProperty(r);return n.constructor.createProperty(r,o),s?Object.getOwnPropertyDescriptor(n,r):void 0})(t,e,i)}var jp,Yp,Bs=y(()=>{ln();jp={attribute:!0,type:String,converter:an,reflect:!1,hasChanged:ir},Yp=(t=jp,e,i)=>{let{kind:o,metadata:n}=i,r=globalThis.litPropertyMetadata.get(n);if(r===void 0&&globalThis.litPropertyMetadata.set(n,r=new Map),o==="setter"&&((t=Object.create(t)).wrapped=!0),r.set(i.name,t),o==="accessor"){let{name:s}=i;return{set(a){let l=e.get.call(this);e.set.call(this,a),this.requestUpdate(s,l,t,!0,a)},init(a){return a!==void 0&&this.C(s,void 0,t,a),a}}}if(o==="setter"){let{name:s}=i;return function(a){let l=this[s];e.call(this,a),this.requestUpdate(s,l,t,!0,a)}}throw Error("Unsupported decorator location: "+o)}});function Et(t){return f({...t,state:!0,attribute:!1})}var vc=y(()=>{Bs();});var yc=y(()=>{});var co,Do=y(()=>{co=(t,e,i)=>(i.configurable=!0,i.enumerable=!0,Reflect.decorate&&typeof e!="object"&&Object.defineProperty(t,e,i),i)});function j(t,e){return(i,o,n)=>{let r=s=>s.renderRoot?.querySelector(t)??null;if(e){let{get:s,set:a}=typeof o=="object"?i:n??(()=>{let l=Symbol();return{get(){return this[l]},set(h){this[l]=h}}})();return co(i,o,{get(){let l=s.call(this);return l===void 0&&(l=r(this),(l!==null||this.hasUpdated)&&a.call(this,l)),l}})}return co(i,o,{get(){return r(this)}})}}var xc=y(()=>{Do();});var kc=y(()=>{Do();});var Cc=y(()=>{Do();});var Sc=y(()=>{Do();});var Lc=y(()=>{Do();});var qt=y(()=>{wc();Bs();vc();yc();xc();kc();Cc();Sc();Lc()});function Zp(t){return t.replace(/[A-Z]/g,e=>`-${e.toLowerCase()}`)}function Ac(t){let{property:e,value:i,element:o}=t;if(i){let n=o.getAttribute("style")||"";n&&(n.match(Kp)||(n+=";"),n+=" ");let r=`${e}: ${i}`;return n.includes(r)?void 0:`${n}${r};`}return null}var Xp,Kp,ur,ht,yt=y(()=>{ut();K();K();qt();Xp=Y`
  :host {
    box-sizing: border-box;
  }

  :host *,
  :host *::before,
  :host *::after {
    box-sizing: inherit;
  }

  [hidden],
  :host([hidden]) {
    display: none !important;
  }
`,Kp=/;\s+$/;ht=class extends Bi{constructor(){super(),gc(this,ur,!1),this.initialReflectedProperties=new Map,this.didSSR=!!this.shadowRoot,this.customStates={set:(e,i)=>{if(this.internals?.states)try{i?this.internals.states.add(e):this.internals.states.delete(e)}catch(o){if(String(o).includes("must start with '--'"))console.error("Your browser implements an outdated version of CustomStateSet. Consider using a polyfill");else throw o}},has:e=>{if(!this.internals?.states)return!1;try{return this.internals.states.has(e)}catch{return!1}}};try{this.internals=this.attachInternals()}catch{console.error("Element internals are not supported in your browser. Consider using a polyfill")}this.customStates.set("wa-defined",!0);let t=this.constructor;for(let[e,i]of t.elementProperties)i.default==="inherit"&&i.initial!==void 0&&typeof e=="string"&&this.customStates.set(`initial-${e}-${i.initial}`,!0)}static get styles(){let t=Array.isArray(this.css)?this.css:this.css?[this.css]:[];return[Xp,...t]}connectedCallback(){super.connectedCallback(),this.didSSR||this.shadowRoot?.prepend(document.createComment(` Web Awesome: https://webawesome.com/docs/components/${this.localName.replace("wa-","")} `)),this.didSSR&&this.updateComplete.then(()=>{this.shadowRoot?.prepend(document.createComment(` Web Awesome: https://webawesome.com/docs/components/${this.localName.replace("wa-","")} `))})}attributeChangedCallback(t,e,i){fc(this,ur)||(this.constructor.elementProperties.forEach((o,n)=>{o.reflect&&this[n]!=null&&this.initialReflectedProperties.set(n,this[n])}),bc(this,ur,!0)),super.attributeChangedCallback(t,e,i)}willUpdate(t){super.willUpdate(t),this.initialReflectedProperties.forEach((e,i)=>{t.has(i)&&this[i]==null&&(this[i]=e)})}firstUpdated(t){super.firstUpdated(t),this.didSSR&&this.shadowRoot?.querySelectorAll("slot").forEach(e=>{e.dispatchEvent(new Event("slotchange",{bubbles:!0,composed:!1,cancelable:!1}))})}update(t){try{super.update(t)}catch(e){if(this.didSSR&&!this.hasUpdated){let i=new Event("lit-hydration-error",{bubbles:!0,composed:!0,cancelable:!1});i.error=e,this.dispatchEvent(i)}throw e}}setStyle(t,e){if(!this.style){let i=Ac({property:Zp(t),value:e,element:this});i&&this.setAttribute("style",i);return}this.style[t]=e}setStyleProperty(t,e){if(!this.style){let i=Ac({property:t,value:e,element:this});i&&this.setAttribute("style",i);return}this.style.setProperty(t,e)}relayNativeEvent(t,e){t.stopImmediatePropagation(),this.dispatchEvent(new t.constructor(t.type,{...t,...e}))}};ur=new WeakMap;u([f()],ht.prototype,"dir",2);u([f()],ht.prototype,"lang",2);u([f({type:Boolean,reflect:!0,attribute:"did-ssr"})],ht.prototype,"didSSR",2)});var _e,qi,mi,fn=y(()=>{_e={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},qi=t=>(...e)=>({_$litDirective$:t,values:e}),mi=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,i,o){this._$Ct=e,this._$AM=i,this._$Ci=o}_$AS(e,i){return this.update(e,i)}update(e,i){return this.render(...i)}}});var Bt,Ec=y(()=>{ti();fn();Bt=qi(class extends mi{constructor(t){if(super(t),t.type!==_e.ATTRIBUTE||t.name!=="class"||t.strings?.length>2)throw Error("`classMap()` can only be used in the `class` attribute and must be the only part in the attribute.")}render(t){return" "+Object.keys(t).filter(e=>t[e]).join(" ")+" "}update(t,[e]){if(this.st===void 0){this.st=new Set,t.strings!==void 0&&(this.nt=new Set(t.strings.join(" ").split(/\s/).filter(o=>o!=="")));for(let o in e)e[o]&&!this.nt?.has(o)&&this.st.add(o);return this.render(e)}let i=t.element.classList;for(let o of this.st)o in e||(i.remove(o),this.st.delete(o));for(let o in e){let n=!!e[o];n===this.st.has(o)||this.nt?.has(o)||(n?(i.add(o),this.st.add(o)):(i.remove(o),this.st.delete(o)))}return Yt}})});var Si=y(()=>{Ec()});var lt,_c=y(()=>{ti();lt=t=>t??wt});var ho=y(()=>{_c()});var qe,Tc=y(()=>{Is();ao();pn();Ms();ge();be();we();ve();ei();xe();Jt();It();Mt();yt();ut();K();qt();Si();ho();qe=class extends ht{constructor(){super(...arguments),this.localize=new _t(this),this.hasSlotController=new Ne(this,"footer","header-actions","label"),this.renderedWatcher=new rc(this,t=>this.handleRenderedChange(t)),this.open=!1,this.label="",this.withoutHeader=!1,this.lightDismiss=!1,this.withFooter=!1,this.withLabel=!1,this.handleDocumentKeyDown=t=>{t.key==="Escape"&&this.open&&Be(this)&&(t.preventDefault(),t.stopPropagation(),this.requestClose(this.dialog))}}firstUpdated(t){super.firstUpdated(t),this.open&&(this.addOpenListeners(),this.dialog.showModal(),ro(this),this.renderedWatcher.start(this.dialog))}disconnectedCallback(){super.disconnectedCallback(),this.renderedWatcher.stop(),so(this),this.removeOpenListeners()}async requestClose(t){let e=new Pe({source:t});if(this.dispatchEvent(e),e.defaultPrevented){this.open=!0,Xt(this.dialog,"pulse");return}this.removeOpenListeners(),await Xt(this.dialog,"hide"),this.open=!1,this.dialog.close(),so(this),this.renderedWatcher.stop();let i=this.originalTrigger;typeof i?.focus=="function"&&setTimeout(()=>i.focus()),this.dispatchEvent(new De)}addOpenListeners(){document.addEventListener("keydown",this.handleDocumentKeyDown),pi(this)}removeOpenListeners(){document.removeEventListener("keydown",this.handleDocumentKeyDown),ye(this)}handleDialogCancel(t){t.preventDefault(),!this.dialog.classList.contains("hide")&&t.target===this.dialog&&Be(this)&&this.requestClose(this.dialog)}handleDialogClick(t){let i=t.target.closest('[data-dialog="close"]');i&&(t.stopPropagation(),this.requestClose(i))}async handleDialogPointerDown(t){t.target===this.dialog&&!sc(t,this.dialog)&&(this.lightDismiss?this.requestClose(this.dialog):await Xt(this.dialog,"pulse"))}handleRenderedChange(t){if(!this.open){this.renderedWatcher.stop();return}!t&&this.dialog.open?(this.removeOpenListeners(),this.dialog.close(),so(this)):t&&!this.dialog.open&&(this.addOpenListeners(),this.dialog.showModal(),ro(this))}handleOpenChange(){this.open&&!this.dialog.open?this.show():!this.open&&this.dialog.open?(this.open=!0,this.requestClose(this.dialog)):this.open||this.renderedWatcher.stop()}async show(){let t=new Me;if(this.dispatchEvent(t),t.defaultPrevented){this.open=!1;return}this.addOpenListeners(),this.originalTrigger=document.activeElement,this.open=!0,this.dialog.showModal(),ro(this),this.renderedWatcher.start(this.dialog),requestAnimationFrame(()=>{let e=this.querySelector("[autofocus]");e&&typeof e.focus=="function"?e.focus():this.dialog.focus()}),await Xt(this.dialog,"show"),this.dispatchEvent(new Fe)}render(){let t=!this.withoutHeader,e=this.hasSlotController.test("footer","withFooter"),i=this.label.length>0||this.hasSlotController.test("label","withLabel");return P`
      <dialog
        part="dialog"
        aria-labelledby=${lt(t&&i?"title":void 0)}
        aria-label=${lt(!t&&this.label?this.label:void 0)}
        class=${Bt({dialog:!0,open:this.open})}
        @cancel=${this.handleDialogCancel}
        @click=${this.handleDialogClick}
        @pointerdown=${this.handleDialogPointerDown}
      >
        ${t?P`
              <div part="header" class="header">
                <h2 part="title" class="title" id="title">
                  <!-- If there's no label, use an invisible character to prevent the header from collapsing -->
                  <slot name="label"> ${this.label.length>0?this.label:"\u200B"} </slot>
                </h2>
                <div part="header-actions" class="header-actions">
                  <slot name="header-actions"></slot>
                  <wa-button
                    part="close-button"
                    exportparts="base:close-button__base, button:close-button__button"
                    class="close"
                    appearance="plain"
                    @click="${o=>this.requestClose(o.target)}"
                  >
                    <wa-icon
                      name="xmark"
                      label=${this.localize.term("close")}
                      library="system"
                      variant="solid"
                    ></wa-icon>
                  </wa-button>
                </div>
              </div>
            `:""}

        <div part="body" class="body"><slot></slot></div>

        <!-- Use a hidden element so we still get "slotchange" events. -->
        <div part="footer" class="footer" ?hidden=${!e}>
          <slot name="footer"></slot>
        </div>
      </dialog>
    `}};qe.css=ac;u([j(".dialog")],qe.prototype,"dialog",2);u([f({type:Boolean,reflect:!0})],qe.prototype,"open",2);u([f({reflect:!0})],qe.prototype,"label",2);u([f({attribute:"without-header",type:Boolean,reflect:!0})],qe.prototype,"withoutHeader",2);u([f({attribute:"light-dismiss",type:Boolean})],qe.prototype,"lightDismiss",2);u([f({attribute:"with-footer",type:Boolean})],qe.prototype,"withFooter",2);u([f({attribute:"with-label",type:Boolean})],qe.prototype,"withLabel",2);u([st("open",{waitUntilFirstUpdate:!0})],qe.prototype,"handleOpenChange",1);qe=u([at("wa-dialog")],qe);document.addEventListener("click",t=>{let e=t.target.closest("[data-dialog]");if(e instanceof Element){let[i,o]=cr(e.getAttribute("data-dialog")||"");if(i==="open"&&o?.length){let r=e.getRootNode().getElementById(o);r?.localName==="wa-dialog"?r.open=!0:console.warn(`A dialog with an ID of "${o}" could not be found in this document.`)}}}),document.addEventListener("pointerdown",()=>{})});var pr,Fo=y(()=>{pr=()=>({checkValidity(t){let e=t.input,i={message:"",isValid:!0,invalidKeys:[]};if(!e)return i;let o=!0;if("checkValidity"in e&&(o=e.checkValidity()),o)return i;if(i.isValid=!1,"validationMessage"in e&&(i.message=e.validationMessage),!("validity"in e))return i.invalidKeys.push("customError"),i;for(let n in e.validity){if(n==="valid")continue;let r=n;e.validity[r]&&i.invalidKeys.push(r)}return i}})});var mr,Bo=y(()=>{mr=class extends Event{constructor(){super("wa-invalid",{bubbles:!0,cancelable:!1,composed:!0})}}});var Gp,ae,uo=y(()=>{Bo();yt();ut();K();qt();Gp=()=>({observedAttributes:["custom-error"],checkValidity(t){let e={message:"",isValid:!0,invalidKeys:[]};return t.customError&&(e.message=t.customError,e.isValid=!1,e.invalidKeys=["customError"]),e}}),ae=class extends ht{constructor(){super(),this.name=null,this.disabled=!1,this.required=!1,this.assumeInteractionOn=["input"],this.validators=[],this.valueHasChanged=!1,this.hasInteracted=!1,this.customError=null,this.emittedEvents=[],this.emitInvalid=t=>{t.target===this&&(this.hasInteracted=!0,this.dispatchEvent(new mr))},this.handleInteraction=t=>{let e=this.emittedEvents;e.includes(t.type)||e.push(t.type),e.length===this.assumeInteractionOn?.length&&(this.hasInteracted=!0)},"addEventListener"in this&&this.addEventListener("invalid",this.emitInvalid)}static get validators(){return[Gp()]}static get observedAttributes(){let t=new Set(super.observedAttributes||[]);for(let e of this.validators)if(e.observedAttributes)for(let i of e.observedAttributes)t.add(i);return[...t]}connectedCallback(){super.connectedCallback(),this.didSSR&&!this.hasUpdated?this.updateComplete.then(()=>{this.updateValidity()}):this.updateValidity(),this.assumeInteractionOn.forEach(t=>{this.addEventListener?.(t,this.handleInteraction)})}firstUpdated(...t){super.firstUpdated(...t),this.updateValidity()}willUpdate(t){if(!!1&&t.has("customError")&&(this.customError||(this.customError=null),this.setCustomValidity(this.customError||"")),t.has("value")||t.has("disabled")||t.has("defaultValue")){let e=this.value;this.updateFormValue(e)}t.has("disabled")&&(this.customStates.set("disabled",this.disabled),(this.hasAttribute("disabled")||!!1&&!this.matches(":disabled"))&&this.toggleAttribute("disabled",this.disabled)),super.willUpdate(t),this.didSSR&&!this.hasUpdated?this.updateComplete.then(()=>this.updateValidity()):this.updateValidity()}updateFormValue(t){if(Array.isArray(t)){if(this.name){let e=new FormData;for(let i of t)e.append(this.name,i);this.setValue(e,e)}}else this.setValue(t,t)}get labels(){return this.internals.labels}getForm(){return this.internals.form}set form(t){t?this.setAttribute("form",t):this.removeAttribute("form")}get form(){return this.internals.form}get validity(){return this.internals.validity}get willValidate(){return this.internals.willValidate}get validationMessage(){return this.internals.validationMessage}checkValidity(){return this.updateValidity(),this.internals.checkValidity()}reportValidity(){return this.updateValidity(),this.hasInteracted=!0,this.internals.reportValidity()}get validationTarget(){return this.input||void 0}setValidity(...t){let e=t[0],i=t[1],o=t[2];o||(o=this.validationTarget),this.internals.setValidity(e,i,o||void 0),this.requestUpdate("validity"),this.setCustomStates()}setCustomStates(){let t=!!this.required,e=this.internals.validity.valid,i=this.hasInteracted;this.customStates.set("required",t),this.customStates.set("optional",!t),this.customStates.set("invalid",!e),this.customStates.set("valid",e),this.customStates.set("user-invalid",!e&&i),this.customStates.set("user-valid",e&&i)}setCustomValidity(t){if(!t){this.customError=null,this.setValidity({});return}this.customError=t,this.setValidity({customError:!0},t,this.validationTarget)}formResetCallback(){this.resetValidity(),this.hasInteracted=!1,this.valueHasChanged=!1,this.emittedEvents=[],this.updateValidity()}formDisabledCallback(t){this.disabled=t,this.updateValidity()}formStateRestoreCallback(t,e){this.didSSR&&!this.hasUpdated?this.updateComplete.then(()=>{this.value=t,e==="restore"&&this.resetValidity(),this.updateValidity()}):(this.value=t,e==="restore"&&this.resetValidity(),this.updateValidity())}setValue(...t){let[e,i]=t;this.internals.setFormValue(e,i)}get allValidators(){let t=this.constructor.validators||[],e=this.validators||[];return[...t,...e]}resetValidity(){this.setCustomValidity(""),this.setValidity({})}updateValidity(){if(this.disabled||this.hasAttribute("disabled")||!this.willValidate){this.resetValidity();return}let t=this.allValidators;if(!t?.length)return;let e={customError:!!this.customError},i=this.validationTarget||this.input||void 0,o="";for(let n of t){let{isValid:r,message:s,invalidKeys:a}=n.checkValidity(this);r||(o||(o=s),a?.length>=0&&a.forEach(l=>e[l]=!0))}o||(o=this.validationMessage),this.setValidity(e,o,i)}};ae.formAssociated=!0;u([f({reflect:!0})],ae.prototype,"name",2);u([f({type:Boolean})],ae.prototype,"disabled",2);u([f({state:!0,attribute:!1})],ae.prototype,"valueHasChanged",2);u([f({state:!0,attribute:!1})],ae.prototype,"hasInteracted",2);u([f({attribute:"custom-error",reflect:!0})],ae.prototype,"customError",2);u([f({attribute:!1,state:!0,type:Object})],ae.prototype,"validity",1)});function ke(t,e){e in zc&&!$c.has(`${t}:${e}`)&&($c.add(`${t}:${e}`),console.warn(`[${t}] size="${e}" is deprecated. Use size="${zc[e]}" instead. The long-form value will be removed in the next major version.`))}var zc,$c,le=y(()=>{zc={small:"s",medium:"m",large:"l"},$c=new Set});var Ue,Te=y(()=>{K();Ue=Y`
  :host([size='xs']) {
    font-size: var(--wa-font-size-xs);
  }

  :host([size='s']),
  :host([size='small']) {
    font-size: var(--wa-font-size-s);
  }

  :host([size='m']),
  :host([size='medium']) {
    font-size: var(--wa-font-size-m);
  }

  :host([size='l']),
  :host([size='large']) {
    font-size: var(--wa-font-size-l);
  }

  :host([size='xl']) {
    font-size: var(--wa-font-size-xl);
  }
`});var No,Ui=y(()=>{K();No=Y`
  :where(:root),
  .wa-neutral,
  :host([variant='neutral']) {
    --wa-color-fill-loud: var(--wa-color-neutral-fill-loud);
    --wa-color-fill-normal: var(--wa-color-neutral-fill-normal);
    --wa-color-fill-quiet: var(--wa-color-neutral-fill-quiet);
    --wa-color-border-loud: var(--wa-color-neutral-border-loud);
    --wa-color-border-normal: var(--wa-color-neutral-border-normal);
    --wa-color-border-quiet: var(--wa-color-neutral-border-quiet);
    --wa-color-on-loud: var(--wa-color-neutral-on-loud);
    --wa-color-on-normal: var(--wa-color-neutral-on-normal);
    --wa-color-on-quiet: var(--wa-color-neutral-on-quiet);
  }

  .wa-brand,
  :host([variant='brand']) {
    --wa-color-fill-loud: var(--wa-color-brand-fill-loud);
    --wa-color-fill-normal: var(--wa-color-brand-fill-normal);
    --wa-color-fill-quiet: var(--wa-color-brand-fill-quiet);
    --wa-color-border-loud: var(--wa-color-brand-border-loud);
    --wa-color-border-normal: var(--wa-color-brand-border-normal);
    --wa-color-border-quiet: var(--wa-color-brand-border-quiet);
    --wa-color-on-loud: var(--wa-color-brand-on-loud);
    --wa-color-on-normal: var(--wa-color-brand-on-normal);
    --wa-color-on-quiet: var(--wa-color-brand-on-quiet);
  }

  .wa-success,
  :host([variant='success']) {
    --wa-color-fill-loud: var(--wa-color-success-fill-loud);
    --wa-color-fill-normal: var(--wa-color-success-fill-normal);
    --wa-color-fill-quiet: var(--wa-color-success-fill-quiet);
    --wa-color-border-loud: var(--wa-color-success-border-loud);
    --wa-color-border-normal: var(--wa-color-success-border-normal);
    --wa-color-border-quiet: var(--wa-color-success-border-quiet);
    --wa-color-on-loud: var(--wa-color-success-on-loud);
    --wa-color-on-normal: var(--wa-color-success-on-normal);
    --wa-color-on-quiet: var(--wa-color-success-on-quiet);
  }

  .wa-warning,
  :host([variant='warning']) {
    --wa-color-fill-loud: var(--wa-color-warning-fill-loud);
    --wa-color-fill-normal: var(--wa-color-warning-fill-normal);
    --wa-color-fill-quiet: var(--wa-color-warning-fill-quiet);
    --wa-color-border-loud: var(--wa-color-warning-border-loud);
    --wa-color-border-normal: var(--wa-color-warning-border-normal);
    --wa-color-border-quiet: var(--wa-color-warning-border-quiet);
    --wa-color-on-loud: var(--wa-color-warning-on-loud);
    --wa-color-on-normal: var(--wa-color-warning-on-normal);
    --wa-color-on-quiet: var(--wa-color-warning-on-quiet);
  }

  .wa-danger,
  :host([variant='danger']) {
    --wa-color-fill-loud: var(--wa-color-danger-fill-loud);
    --wa-color-fill-normal: var(--wa-color-danger-fill-normal);
    --wa-color-fill-quiet: var(--wa-color-danger-fill-quiet);
    --wa-color-border-loud: var(--wa-color-danger-border-loud);
    --wa-color-border-normal: var(--wa-color-danger-border-normal);
    --wa-color-border-quiet: var(--wa-color-danger-border-quiet);
    --wa-color-on-loud: var(--wa-color-danger-on-loud);
    --wa-color-on-normal: var(--wa-color-danger-on-normal);
    --wa-color-on-quiet: var(--wa-color-danger-on-quiet);
  }
`});var Ic,fr=y(()=>{K();Ic=Y`
  @layer wa-component {
    /* Apply relative positioning only when needed to position wa-badge
     * This avoids creating a new stacking context for every button
     */

    /*
     * This rule needs to be before
     * :host {
         &:has(wa-badge) { position: relative; }
       }
     * Or else Safari breaks due to some unknown issue with Safari's CSS handling.
     * https://github.com/shoelace-style/webawesome/issues/3113
     */
    :host(:has(wa-badge)) {
      position: relative;
    }

    :host {
      display: inline-block;

      /* Workaround because Chrome doesn't like :host(:has()) below
       * https://issues.chromium.org/issues/40062355
       * Firefox doesn't like this nested rule, so both are needed */
      &:has(wa-badge) {
        position: relative;
      }
    }
  }

  .button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    text-decoration: none;
    user-select: none;
    -webkit-user-select: none;
    white-space: nowrap;
    vertical-align: middle;
    transition-property: background, border, box-shadow, color, opacity, transform;
    transition-duration: var(--wa-transition-fast);
    transition-timing-function: var(--wa-transition-easing);
    transform-origin: center;
    cursor: pointer;
    padding: 0 var(--wa-form-control-padding-inline);
    font-family: inherit;
    font-size: inherit;
    font-weight: var(--wa-font-weight-action);
    height: var(--wa-form-control-height);
    width: 100%;

    background-color: var(--wa-color-fill-loud, var(--wa-color-neutral-fill-loud));

    border-color: transparent;
    color: var(--wa-color-on-loud, var(--wa-color-neutral-on-loud));
    border-start-start-radius: var(--_button-start-start-radius, var(--wa-form-control-border-radius));
    border-start-end-radius: var(--_button-start-end-radius, var(--wa-form-control-border-radius));
    border-end-start-radius: var(--_button-end-start-radius, var(--wa-form-control-border-radius));
    border-end-end-radius: var(--_button-end-end-radius, var(--wa-form-control-border-radius));
    border-style: var(--wa-form-control-border-style);
    border-width: var(--wa-form-control-border-width);
  }

  /* Hover and active transforms */
  .button:not(.disabled):not(.loading) {
    @media (hover: hover) {
      &:hover {
        transform: var(--wa-button-transform-hover);
      }
    }
    &:active {
      transform: var(--wa-button-transform-active);
    }

    @media (prefers-reduced-motion: reduce) {
      &:hover,
      &:active {
        transform: none;
      }
    }
  }

  /* Appearance modifiers */
  :host([appearance='plain']) {
    /* Indentation overrides for grouping */
    margin-inline-start: var(--_button-horizontal-indent);
    margin-block-start: var(--_button-vertical-indent);

    .button {
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      background-color: transparent;
      border-color: transparent;
    }
    @media (hover: hover) {
      .button:not(.disabled):not(.loading):hover {
        color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
        background-color: var(--wa-color-fill-quiet, var(--wa-color-neutral-fill-quiet));
      }
    }
    .button:not(.disabled):not(.loading):active {
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      background-color: color-mix(
        in oklab,
        var(--wa-color-fill-quiet, var(--wa-color-neutral-fill-quiet)),
        var(--wa-color-mix-active)
      );
    }
  }

  :host([appearance='outlined']) {
    /* Indentation overrides for grouping outlined */
    margin-inline-start: var(--_button-horizontal-indent-outlined);
    margin-block-start: var(--_button-vertical-indent-outlined);

    .button {
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      background-color: transparent;
      border-color: var(--wa-color-border-loud, var(--wa-color-neutral-border-loud));
    }
    @media (hover: hover) {
      .button:not(.disabled):not(.loading):hover {
        color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
        background-color: var(--wa-color-fill-quiet, var(--wa-color-neutral-fill-quiet));
      }
    }
    .button:not(.disabled):not(.loading):active {
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      background-color: color-mix(
        in oklab,
        var(--wa-color-fill-quiet, var(--wa-color-neutral-fill-quiet)),
        var(--wa-color-mix-active)
      );
    }
  }

  :host([appearance='filled']) {
    /* Indentation overrides for grouping */
    margin-inline-start: var(--_button-horizontal-indent);
    margin-block-start: var(--_button-vertical-indent);

    .button {
      color: var(--wa-color-on-normal, var(--wa-color-neutral-on-normal));
      background-color: var(--wa-color-fill-normal, var(--wa-color-neutral-fill-normal));
      border-color: transparent;
    }
    @media (hover: hover) {
      .button:not(.disabled):not(.loading):hover {
        color: var(--wa-color-on-normal, var(--wa-color-neutral-on-normal));
        background-color: color-mix(
          in oklab,
          var(--wa-color-fill-normal, var(--wa-color-neutral-fill-normal)),
          var(--wa-color-mix-hover)
        );
      }
    }
    .button:not(.disabled):not(.loading):active {
      color: var(--wa-color-on-normal, var(--wa-color-neutral-on-normal));
      background-color: color-mix(
        in oklab,
        var(--wa-color-fill-normal, var(--wa-color-neutral-fill-normal)),
        var(--wa-color-mix-active)
      );
    }
  }

  :host([appearance='filled-outlined']) {
    /* Indentation overrides for grouping outlined */
    margin-inline-start: var(--_button-horizontal-indent-outlined);
    margin-block-start: var(--_button-vertical-indent-outlined);

    .button {
      color: var(--wa-color-on-normal, var(--wa-color-neutral-on-normal));
      background-color: var(--wa-color-fill-normal, var(--wa-color-neutral-fill-normal));
      border-color: var(--wa-color-border-normal, var(--wa-color-neutral-border-normal));
    }
    @media (hover: hover) {
      .button:not(.disabled):not(.loading):hover {
        color: var(--wa-color-on-normal, var(--wa-color-neutral-on-normal));
        background-color: color-mix(
          in oklab,
          var(--wa-color-fill-normal, var(--wa-color-neutral-fill-normal)),
          var(--wa-color-mix-hover)
        );
      }
    }
    .button:not(.disabled):not(.loading):active {
      color: var(--wa-color-on-normal, var(--wa-color-neutral-on-normal));
      background-color: color-mix(
        in oklab,
        var(--wa-color-fill-normal, var(--wa-color-neutral-fill-normal)),
        var(--wa-color-mix-active)
      );
    }
  }

  :host([appearance='accent']) {
    /* Indentation overrides for grouping */
    margin-inline-start: var(--_button-horizontal-indent);
    margin-block-start: var(--_button-vertical-indent);

    .button {
      color: var(--wa-color-on-loud, var(--wa-color-neutral-on-loud));
      background-color: var(--wa-color-fill-loud, var(--wa-color-neutral-fill-loud));
      border-color: transparent;
    }
    @media (hover: hover) {
      .button:not(.disabled):not(.loading):hover {
        background-color: color-mix(
          in oklab,
          var(--wa-color-fill-loud, var(--wa-color-neutral-fill-loud)),
          var(--wa-color-mix-hover)
        );
      }
    }
    .button:not(.disabled):not(.loading):active {
      background-color: color-mix(
        in oklab,
        var(--wa-color-fill-loud, var(--wa-color-neutral-fill-loud)),
        var(--wa-color-mix-active)
      );
    }
  }

  /* Focus states */
  .button:focus {
    outline: none;
  }

  .button:focus-visible {
    outline: var(--wa-focus-ring);
    outline-offset: var(--wa-focus-ring-offset);
  }

  /* Disabled state */
  :host([disabled]) {
    opacity: 0.5;
    cursor: not-allowed;

    /* When disabled, prevent mouse events from bubbling up from children */
    .button {
      pointer-events: none;
    }
  }

  /* Keep it last so Safari doesn't stop parsing this block */
  .button::-moz-focus-inner {
    border: 0;
  }

  /* Icon buttons */
  .button.is-icon-button {
    outline-offset: 2px;
    width: var(--wa-form-control-height);
    aspect-ratio: 1;
  }

  /* Icon buttons with a caret need to grow to fit both the icon and the caret */
  .button.is-icon-button.caret {
    width: auto;
    aspect-ratio: auto;
    min-width: var(--wa-form-control-height);
  }

  /* Pill modifier */
  :host([pill]) .button {
    border-start-start-radius: var(--_button-start-start-radius, var(--wa-border-radius-pill));
    border-start-end-radius: var(--_button-start-end-radius, var(--wa-border-radius-pill));
    border-end-start-radius: var(--_button-end-start-radius, var(--wa-border-radius-pill));
    border-end-end-radius: var(--_button-end-end-radius, var(--wa-border-radius-pill));
  }

  /*
   * Label
   */

  .start,
  .end {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    pointer-events: none;
  }

  .label {
    display: inline-block;
  }

  .is-icon-button .label {
    display: flex;
    justify-content: center;
  }

  .label::slotted(wa-icon) {
    align-self: center;
  }

  /*
   * Caret modifier
   */

  wa-icon[part='caret'] {
    display: flex;
    align-self: center;
    align-items: center;

    &::part(svg) {
      width: 0.875em;
      height: 0.875em;
    }

    .button:has(&) .end {
      display: none;
    }
  }

  /*
   * Loading modifier
   */

  .loading {
    position: relative;
    cursor: wait;

    .start,
    .label,
    .end,
    .caret {
      /* Hidden with opacity, not visibility, so the label stays in the accessibility tree */
      opacity: 0;

      /* Unlike visibility: hidden, opacity leaves the content clickable */
      pointer-events: none;
    }

    wa-spinner {
      --indicator-color: currentColor;
      --track-color: color-mix(in oklab, currentColor, transparent 90%);

      position: absolute;
      font-size: 1em;
      height: 1em;
      width: 1em;
      top: calc(50% - 0.5em);
      left: calc(50% - 0.5em);
    }
  }

  /*
   * Badges
   */

  .button ::slotted(wa-badge) {
    border-color: var(--wa-color-surface-default);
    position: absolute;
    inset-block-start: 0;
    inset-inline-end: 0;
    translate: 50% -50%;
    pointer-events: none;
  }

  :host(:dir(rtl)) ::slotted(wa-badge) {
    translate: -50% -50%;
  }

  /*
  * Button spacing
  */

  slot[name='start']::slotted(*) {
    margin-inline-end: 0.75em;
  }

  slot[name='end']::slotted(*),
  .button:not(.visually-hidden-label) [part='caret'] {
    margin-inline-start: 0.75em;
  }
`});var Oc,Qp,Ns,Rc,qs,gr,J1,t3,Mc=y(()=>{ti();Oc=Symbol.for(""),Qp=t=>{if(t?.r===Oc)return t?._$litStatic$},Ns=(t,...e)=>({_$litStatic$:e.reduce((i,o,n)=>i+(r=>{if(r._$litStatic$!==void 0)return r._$litStatic$;throw Error(`Value passed to 'literal' function must be a 'literal' result: ${r}. Use 'unsafeStatic' to pass non-literal values, but
            take care to ensure page security.`)})(o)+t[n+1],t[0]),r:Oc}),Rc=new Map,qs=t=>(e,...i)=>{let o=i.length,n,r,s=[],a=[],l,h=0,d=!1;for(;h<o;){for(l=e[h];h<o&&(r=i[h],(n=Qp(r))!==void 0);)l+=n+e[++h],d=!0;h!==o&&a.push(r),s.push(l),h++}if(h===o&&s.push(e[o]),d){let p=s.join("$$lit$$");(e=Rc.get(p))===void 0&&(s.raw=s,Rc.set(p,e=s)),i=a}return t(e,...i)},gr=qs(P),J1=qs(Gl),t3=qs(Ql)});var Pc=y(()=>{Mc()});var rt,Us=y(()=>{Fo();uo();Bo();le();xe();Te();Ui();fr();It();Mt();ut();qt();Si();ho();Pc();rt=class extends ae{constructor(){super(...arguments),this.assumeInteractionOn=["click"],this.hasSlotController=new Ne(this,"[default]","start","end"),this.localize=new _t(this),this.invalid=!1,this.isIconButton=!1,this.title="",this.variant="neutral",this.appearance="accent",this.size="m",this.withCaret=!1,this.withStart=!1,this.withEnd=!1,this.disabled=!1,this.loading=!1,this.pill=!1,this.type="button"}static get validators(){return[...super.validators,pr()]}handleSizeChange(){ke(this.localName,this.size)}constructLightDOMButton(){let t=document.createElement("button");for(let e of this.attributes)e.name!=="style"&&t.setAttribute(e.name,e.value);return t.type=this.type,t.style.position="absolute !important",t.style.width="0 !important",t.style.height="0 !important",t.style.clipPath="inset(50%) !important",t.style.overflow="hidden !important",t.style.whiteSpace="nowrap !important",this.name&&(t.name=this.name),t.value=this.value||"",t}handleClick(t){if(this.disabled||this.loading){t.preventDefault(),t.stopImmediatePropagation();return}if(this.type!=="submit"&&this.type!=="reset"||!this.getForm())return;let i=!1,o=()=>{if(i||(i=!0,window.removeEventListener("click",n),t.defaultPrevented))return;let r=this.constructLightDOMButton();this.parentElement?.append(r),r.click(),r.remove()},n=r=>{r===t&&o()};window.addEventListener("click",n),setTimeout(o)}handleInvalid(){this.dispatchEvent(new mr)}handleLabelSlotChange(){let t=this.labelSlot.assignedNodes({flatten:!0}),e=!1,i=!1,o=!1,n=!1;[...t].forEach(r=>{if(r.nodeType===Node.ELEMENT_NODE){let s=r;s.localName==="wa-icon"?(i=!0,e||(e=s.label!==void 0)):n=!0}else r.nodeType===Node.TEXT_NODE&&(r.textContent?.trim()||"").length>0&&(o=!0)}),this.isIconButton=i&&!o&&!n,this.customStates.set("icon-button",this.isIconButton),this.isIconButton&&!e&&console.warn('Icon buttons must have a label for screen readers. Add <wa-icon label="..."> to remove this warning.',this)}isButton(){return!this.href}isLink(){return!!this.href}handleDisabledChange(){this.customStates.set("disabled",this.disabled),this.updateValidity()}handleHrefChange(){this.customStates.set("link",this.isLink())}handleLoadingChange(){this.customStates.set("loading",this.loading)}setValue(...t){}click(){this.button.click()}focus(t){this.button.focus(t)}blur(){this.button.blur()}render(){let t=this.isLink(),e=t?Ns`a`:Ns`button`;return gr`
      <${e}
        part="base button"
        class=${Bt({button:!0,caret:this.withCaret,disabled:this.disabled,loading:this.loading,rtl:this.localize.dir()==="rtl","has-label":this.hasSlotController.test("[default]"),"has-start":this.hasSlotController.test("start","withStart"),"has-end":this.hasSlotController.test("end","withEnd"),"is-icon-button":this.isIconButton})}
        ?disabled=${lt(t?void 0:this.disabled)}
        type=${lt(t?void 0:this.type)}
        title=${this.title}
        name=${lt(t?void 0:this.name)}
        value=${lt(t?void 0:this.value)}
        href=${lt(t?this.href:void 0)}
        target=${lt(t?this.target:void 0)}
        download=${lt(t?this.download:void 0)}
        rel=${lt(t&&this.rel?this.rel:void 0)}
        role=${lt(t?void 0:"button")}
        aria-disabled=${lt(t&&this.disabled?"true":void 0)}
        aria-busy=${this.loading?"true":"false"}
        tabindex=${this.disabled?"-1":"0"}
        @invalid=${this.isButton()?this.handleInvalid:null}
        @click=${this.handleClick}
      >
        <slot name="start" part="start" class="start"></slot>
        <slot part="label" class="label" @slotchange=${this.handleLabelSlotChange}></slot>
        <slot name="end" part="end" class="end"></slot>
        ${this.withCaret?gr`
                <wa-icon part="caret" class="caret" library="system" name="chevron-down" variant="solid"></wa-icon>
              `:""}
        ${this.loading?gr`<wa-spinner part="spinner"></wa-spinner>`:""}
      </${e}>
    `}};rt.shadowRootOptions={...ae.shadowRootOptions,delegatesFocus:!0};rt.css=[Ic,No,Ue];u([j(".button")],rt.prototype,"button",2);u([j("slot:not([name])")],rt.prototype,"labelSlot",2);u([Et()],rt.prototype,"invalid",2);u([Et()],rt.prototype,"isIconButton",2);u([f()],rt.prototype,"title",2);u([f({reflect:!0})],rt.prototype,"variant",2);u([f({reflect:!0})],rt.prototype,"appearance",2);u([f({reflect:!0})],rt.prototype,"size",2);u([st("size")],rt.prototype,"handleSizeChange",1);u([f({attribute:"with-caret",type:Boolean,reflect:!0})],rt.prototype,"withCaret",2);u([f({attribute:"with-start",type:Boolean})],rt.prototype,"withStart",2);u([f({attribute:"with-end",type:Boolean})],rt.prototype,"withEnd",2);u([f({type:Boolean})],rt.prototype,"disabled",2);u([f({type:Boolean,reflect:!0})],rt.prototype,"loading",2);u([f({type:Boolean,reflect:!0})],rt.prototype,"pill",2);u([f()],rt.prototype,"type",2);u([f({reflect:!0})],rt.prototype,"name",2);u([f({reflect:!0})],rt.prototype,"value",2);u([f({reflect:!0})],rt.prototype,"href",2);u([f()],rt.prototype,"target",2);u([f()],rt.prototype,"rel",2);u([f()],rt.prototype,"download",2);u([f({attribute:"formaction"})],rt.prototype,"formAction",2);u([f({attribute:"formenctype"})],rt.prototype,"formEnctype",2);u([f({attribute:"formmethod"})],rt.prototype,"formMethod",2);u([f({attribute:"formnovalidate",type:Boolean})],rt.prototype,"formNoValidate",2);u([f({attribute:"formtarget"})],rt.prototype,"formTarget",2);u([st("disabled",{waitUntilFirstUpdate:!0})],rt.prototype,"handleDisabledChange",1);u([st("href")],rt.prototype,"handleHrefChange",1);u([st("loading",{waitUntilFirstUpdate:!0})],rt.prototype,"handleLoadingChange",1);rt=u([at("wa-button")],rt);rt.disableWarning?.("change-in-update")});var Dc,br=y(()=>{K();Dc=Y`
  :host {
    --track-width: 2px;
    --track-color: var(--wa-color-neutral-fill-normal);
    --indicator-color: var(--wa-color-brand-fill-loud);
    --speed: 2s;
    --size: 1em;

    /*
      Resizing a spinner element using anything but font-size will break the animation because the animation uses em
      units. Therefore, if a spinner is used in a flex container without \`flex: none\` applied, the spinner can
      grow/shrink and break the animation. The use of \`flex: none\` on the host element prevents this by always having
      the spinner sized according to its actual dimensions.
    */
    flex: none;
    display: inline-flex;
    width: var(--size);
    height: var(--size);
  }

  svg {
    width: 100%;
    height: 100%;
    aspect-ratio: 1;
    animation: spin var(--speed) linear infinite;
  }

  .track,
  .indicator {
    --radius: calc(var(--size) / 2 - var(--track-width) / 2);
    --circumference: calc(var(--radius) * 2 * 3.141592654);

    cx: calc(var(--size) / 2);
    cy: calc(var(--size) / 2);
    r: var(--radius);
    fill: none;
    stroke-width: var(--track-width);
  }

  .track {
    stroke: var(--track-color);
  }

  .indicator {
    stroke: var(--indicator-color);
    stroke-linecap: round;
    stroke-dasharray: calc(0.597 * var(--circumference)), calc(0.796 * var(--circumference));
    stroke-dashoffset: calc(-0.04 * var(--circumference));
    animation: dash 1.5s ease-in-out infinite;
  }

  @keyframes spin {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  @keyframes dash {
    0% {
      stroke-dasharray: calc(0.008 * var(--circumference)), calc(1.194 * var(--circumference));
      stroke-dashoffset: 0;
    }
    50% {
      stroke-dasharray: calc(0.716 * var(--circumference)), calc(1.194 * var(--circumference));
      stroke-dashoffset: calc(-0.278 * var(--circumference));
    }
    100% {
      stroke-dasharray: calc(0.716 * var(--circumference)), calc(1.194 * var(--circumference));
      stroke-dashoffset: calc(-0.987 * var(--circumference));
    }
  }
`});var Hs,Ws=y(()=>{br();Mt();yt();ut();K();qt();Hs=class extends ht{constructor(){super(...arguments),this.localize=new _t(this)}render(){return P`
      <svg
        part="base spinner"
        role="progressbar"
        aria-label=${this.localize.term("loading")}
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <circle class="track" />
        <circle class="indicator" />
      </svg>
    `}};Hs.css=Dc;Hs=u([at("wa-spinner")],Hs)});var Fc,oi=y(()=>{K();Fc=Y`
  :host {
    --primary-color: currentColor;
    --primary-opacity: 1;
    --secondary-color: currentColor;
    --secondary-opacity: 0.4;
    --rotate-angle: 0deg;

    box-sizing: content-box;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    vertical-align: -0.125em;
  }

  /* #region Canvas — the box the icon is centered within (mirrors Font Awesome's icon canvas). Orthogonal to font-size. */

  /* Fixed width (default): 1.25em × 1em (20 × 16px) */
  :host(:not([canvas])),
  :host([canvas='fixed']) {
    width: 1.25em;
    height: 1em;
    min-width: 1.25em; /* <-- this is what Safari respects for intrinsic */
    min-height: 1em;
  }

  /* Auto: hug the icon's width. \`auto-width\` is the deprecated alias for canvas="auto". */
  :host([canvas='auto']),
  :host([auto-width]:not([canvas])) {
    width: auto;
    height: 1em;
  }

  /* Square: 1.25em × 1.25em (20 × 20px) */
  :host([canvas='square']) {
    width: 1.25em;
    height: 1.25em;
    min-width: 1.25em;
    min-height: 1.25em;
  }

  /* Roomy: 1.5em × 1.5em (24 × 24px) */
  :host([canvas='roomy']) {
    width: 1.5em;
    height: 1.5em;
    min-width: 1.5em;
    min-height: 1.5em;
  }

  /* #endregion */

  svg {
    /* NOTE: Avoid setting fill here. A stylesheet rule beats SVG presentation attributes, breaking stroke-based
       libraries like Lucide (fill="none" stroke="currentColor") and attribute-based mutators (issue #1733). The default
       library applies fill="currentColor" in its mutator instead. */
    height: 1em;
    overflow: visible;
    width: auto;

    /* Sprite sheet svgs have no viewBox or width, so default to square instead of 300px */
    &:not([viewBox], [width]) {
      aspect-ratio: 1;
    }

    /* Duotone colors with path-specific opacity fallback */
    path[data-duotone-primary] {
      color: var(--primary-color);
      opacity: var(--path-opacity, var(--primary-opacity));
    }

    path[data-duotone-secondary] {
      color: var(--secondary-color);
      opacity: var(--path-opacity, var(--secondary-opacity));
    }
  }

  /* Rotation */
  :host([rotate]) {
    transform: rotate(var(--rotate-angle, 0deg));
  }

  /* Flipping */
  :host([flip='x']) {
    transform: scaleX(-1);
  }
  :host([flip='y']) {
    transform: scaleY(-1);
  }
  :host([flip='both']) {
    transform: scale(-1, -1);
  }

  /* Rotation and Flipping combined */
  :host([rotate][flip='x']) {
    transform: rotate(var(--rotate-angle, 0deg)) scaleX(-1);
  }
  :host([rotate][flip='y']) {
    transform: rotate(var(--rotate-angle, 0deg)) scaleY(-1);
  }
  :host([rotate][flip='both']) {
    transform: rotate(var(--rotate-angle, 0deg)) scale(-1, -1);
  }

  /* #region Animations — ported from Font Awesome 7.3 (--fa-* props mapped to wa-icon's --* names) */

  :host([animation='beat']) {
    animation-name: beat;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-in-out);
  }

  :host([animation='bounce']) {
    animation-name: bounce;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, cubic-bezier(0.28, 0.84, 0.42, 1));
  }

  :host([animation='fade']) {
    animation-name: fade;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-in-out);
  }

  :host([animation='beat-fade']) {
    animation-name: beat-fade;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-in-out);
  }

  :host([animation='flip']) {
    animation-name: flip;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1.5s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-in-out);
  }

  :host([animation='flip-360']) {
    animation-name: flip-360;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-in-out);
  }

  :host([animation='shake']) {
    animation-name: shake;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 0.75s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-in-out);
  }

  :host([animation='spin']) {
    animation-name: spin;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 2s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, linear);
  }

  :host([animation='spin-pulse']) {
    animation-name: spin;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, steps(8));
  }

  /* spin-reverse is FA's reverse modifier expressed as a standalone value; reverse any spin via --animation-direction: reverse */
  :host([animation='spin-reverse']) {
    animation-name: spin;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, reverse);
    animation-duration: var(--animation-duration, 2s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, linear);
  }

  :host([animation='spin-snap']) {
    animation-name: spin-snap;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 3s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, linear);
  }

  :host([animation='spin-snap-4']) {
    animation-name: spin-snap-4;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 2.4s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, linear);
  }

  :host([animation='spin-snap-8']) {
    animation-name: spin-snap-8;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 4s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, linear);
  }

  :host([animation='buzz']) {
    animation-name: buzz;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 0.6s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, linear);
  }

  :host([animation='wag']) {
    animation-name: wag;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 0.9s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-out);
    transform-origin: bottom center;
  }

  :host([animation='float']) {
    animation-name: float;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 3s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-in-out);
    will-change: transform;
  }

  :host([animation='swing']) {
    animation-name: swing;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 1.2s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-out);
    transform-origin: top center;
  }

  :host([animation='jello']) {
    animation-name: jello;
    animation-delay: var(--animation-delay, 0s);
    animation-direction: var(--animation-direction, normal);
    animation-duration: var(--animation-duration, 0.9s);
    animation-iteration-count: var(--animation-iteration-count, infinite);
    animation-timing-function: var(--animation-timing, ease-out);
  }

  @media (prefers-reduced-motion: reduce) {
    :host([animation='beat']),
    :host([animation='bounce']),
    :host([animation='fade']),
    :host([animation='beat-fade']),
    :host([animation='flip']),
    :host([animation='flip-360']),
    :host([animation='shake']),
    :host([animation='spin']),
    :host([animation='spin-pulse']),
    :host([animation='spin-reverse']),
    :host([animation='spin-snap']),
    :host([animation='spin-snap-4']),
    :host([animation='spin-snap-8']),
    :host([animation='buzz']),
    :host([animation='wag']),
    :host([animation='float']),
    :host([animation='swing']),
    :host([animation='jello']) {
      animation: none !important;
      transition: none !important;
    }
  }

  /* #endregion */

  /* #region Keyframes — ported verbatim from Font Awesome 7.3 */

  @keyframes beat {
    0% {
      transform: scale(1);
    }
    25% {
      transform: scale(calc(1.25 * var(--beat-scale, 1.25)));
    }
    45% {
      transform: scale(calc(1.22 * var(--beat-scale, 1.22)));
    }
    65% {
      transform: scale(calc(1.25 * var(--beat-scale, 1.25)));
    }
    90% {
      transform: scale(1);
    }
  }

  @keyframes bounce {
    0% {
      transform: scale(1, 1) translateY(0);
      /* No fallback by design (ported from FA 7.3): the first segment uses the user's --animation-timing or the CSS
         initial ease, while the explicit cubic-beziers on later stops drive the bounce physics. */
      animation-timing-function: var(--animation-timing);
    }
    14% {
      transform: scale(var(--bounce-start-scale-x, 1.06), var(--bounce-start-scale-y, 0.94))
        translateY(var(--bounce-anticipation, 3px));
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 0.33);
    }
    32% {
      transform: scale(var(--bounce-jump-scale-x, 0.94), var(--bounce-jump-scale-y, 1.12))
        translateY(calc(-1 * var(--bounce-height, 0.5em)));
      animation-timing-function: cubic-bezier(0.33, 0.66, 0.66, 1);
    }
    52% {
      transform: scale(1, 1) translateY(calc(-1 * var(--bounce-height, 0.5em) * 1.1));
      animation-timing-function: cubic-bezier(0.5, 0, 1, 0.5);
    }
    70% {
      transform: scale(var(--bounce-land-scale-x, 1.06), var(--bounce-land-scale-y, 0.92)) translateY(0);
      animation-timing-function: cubic-bezier(0.33, 0.33, 0.66, 1);
    }
    85% {
      transform: scale(0.98, 1.04) translateY(calc(-2px * var(--bounce-rebound, 1)));
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 1);
    }
    100% {
      transform: scale(1, 1) translateY(0);
    }
  }

  @keyframes fade {
    0% {
      opacity: 1;
      transform: scale(1);
      animation-timing-function: cubic-bezier(0.2, 0, 0.4, 1);
    }
    40% {
      opacity: var(--fade-opacity, 0.4);
      transform: scale(0.98);
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    100% {
      opacity: 1;
      transform: scale(1);
    }
  }

  @keyframes beat-fade {
    0% {
      opacity: var(--beat-fade-opacity, 0.4);
      transform: scale(1);
      animation-timing-function: cubic-bezier(0.2, 0, 0.4, 1);
    }
    25% {
      opacity: calc(var(--beat-fade-opacity, 0.4) + 0.4);
      transform: scale(var(--beat-fade-scale, 1.28));
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    45% {
      opacity: 1;
      transform: scale(var(--beat-fade-scale, 1.25));
      animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    }
    65% {
      opacity: calc(var(--beat-fade-opacity, 0.4) + 0.4);
      transform: scale(var(--beat-fade-scale, 1.28));
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    100% {
      opacity: var(--beat-fade-opacity, 0.4);
      transform: scale(1);
    }
  }

  @keyframes flip {
    0% {
      transform: perspective(2em) scale(1) rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), 0deg);
      animation-timing-function: cubic-bezier(0.2, 0, 0.4, 1);
    }
    8% {
      transform: perspective(2em) scale(var(--flip-anticipation-scale, 0.95))
        rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), 0deg);
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 0.33);
    }
    35% {
      transform: perspective(2em) scale(1)
        rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), calc(var(--flip-angle, -360deg) * 0.6));
      animation-timing-function: linear;
    }
    65% {
      transform: perspective(2em) scale(1)
        rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), calc(var(--flip-angle, -360deg) * 0.5));
      animation-timing-function: cubic-bezier(0.33, 0.66, 0.66, 1);
    }
    92% {
      transform: perspective(2em) scale(1)
        rotate3d(
          var(--flip-x, 0),
          var(--flip-y, 1),
          var(--flip-z, 0),
          calc(var(--flip-angle, -360deg) * var(--flip-overshoot, 1.04))
        );
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 1);
    }
    100% {
      transform: perspective(2em) scale(1)
        rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), var(--flip-angle, -360deg));
    }
  }

  @keyframes flip-360 {
    0% {
      transform: perspective(2em) scale(1) rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), 0deg);
      animation-timing-function: cubic-bezier(0.2, 0, 0.4, 1);
    }
    8% {
      transform: perspective(2em) scale(var(--flip-anticipation-scale, 0.95))
        rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), 0deg);
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 0.33);
    }
    50% {
      transform: perspective(2em) scale(1)
        rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), calc(var(--flip-angle, -360deg) * 0.6));
      animation-timing-function: cubic-bezier(0.33, 0.66, 0.66, 1);
    }
    80% {
      transform: perspective(2em) scale(1)
        rotate3d(
          var(--flip-x, 0),
          var(--flip-y, 1),
          var(--flip-z, 0),
          calc(var(--flip-angle, -360deg) * var(--flip-overshoot, 1.04))
        );
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 1);
    }
    100% {
      transform: perspective(2em) scale(1)
        rotate3d(var(--flip-x, 0), var(--flip-y, 1), var(--flip-z, 0), var(--flip-angle, -360deg));
    }
  }

  @keyframes shake {
    0% {
      transform: rotate(0deg);
      animation-timing-function: cubic-bezier(0.2, 0, 0.8, 1);
    }
    8% {
      transform: rotate(35deg) translateX(1px);
      animation-timing-function: cubic-bezier(0.3, 0, 0.7, 1);
    }
    20% {
      transform: rotate(-22deg) translateX(-1px);
      animation-timing-function: cubic-bezier(0.3, 0, 0.7, 1);
    }
    35% {
      transform: rotate(15deg) translateX(1px);
      animation-timing-function: cubic-bezier(0.3, 0, 0.7, 1);
    }
    50% {
      transform: rotate(-9deg);
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    65% {
      transform: rotate(5deg);
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    78% {
      transform: rotate(-3deg);
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    90% {
      transform: rotate(1deg);
      animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    }
    100% {
      transform: rotate(0deg);
    }
  }

  @keyframes spin {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  @keyframes spin-snap {
    0% {
      transform: rotate(0deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    12% {
      transform: rotate(60deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    16.67% {
      transform: rotate(60deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    28.67% {
      transform: rotate(120deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    33.33% {
      transform: rotate(120deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    45.33% {
      transform: rotate(180deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    50% {
      transform: rotate(180deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    62% {
      transform: rotate(240deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    66.67% {
      transform: rotate(240deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    78.67% {
      transform: rotate(300deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    83.33% {
      transform: rotate(300deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    95.33% {
      transform: rotate(360deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  @keyframes spin-snap-4 {
    0% {
      transform: rotate(0deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    15% {
      transform: rotate(90deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    25% {
      transform: rotate(90deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    40% {
      transform: rotate(180deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    50% {
      transform: rotate(180deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    65% {
      transform: rotate(270deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    75% {
      transform: rotate(270deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    90% {
      transform: rotate(360deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  @keyframes spin-snap-8 {
    0% {
      transform: rotate(0deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    9% {
      transform: rotate(45deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    12.5% {
      transform: rotate(45deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    21.5% {
      transform: rotate(90deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    25% {
      transform: rotate(90deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    34% {
      transform: rotate(135deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    37.5% {
      transform: rotate(135deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    46.5% {
      transform: rotate(180deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    50% {
      transform: rotate(180deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    59% {
      transform: rotate(225deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    62.5% {
      transform: rotate(225deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    71.5% {
      transform: rotate(270deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    75% {
      transform: rotate(270deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    84% {
      transform: rotate(315deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    87.5% {
      transform: rotate(315deg);
      animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
    }
    96.5% {
      transform: rotate(360deg);
      animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  @keyframes buzz {
    0% {
      transform: translateX(0) rotate(0deg);
      animation-timing-function: cubic-bezier(0.1, 0, 0.9, 1);
    }
    5% {
      transform: translateX(var(--buzz-distance, 4px)) rotate(0.5deg);
    }
    10% {
      transform: translateX(calc(-1 * var(--buzz-distance, 4px))) rotate(-0.5deg);
    }
    15% {
      transform: translateX(var(--buzz-distance, 4px)) rotate(0.3deg);
    }
    20% {
      transform: translateX(calc(-1 * var(--buzz-distance, 4px))) rotate(-0.3deg);
    }
    25% {
      transform: translateX(calc(var(--buzz-distance, 4px) * 0.7)) rotate(0.2deg);
    }
    30% {
      transform: translateX(calc(-1 * var(--buzz-distance, 4px) * 0.7)) rotate(-0.2deg);
    }
    35% {
      transform: translateX(calc(var(--buzz-distance, 4px) * 0.4)) rotate(0.1deg);
    }
    40% {
      transform: translateX(0) rotate(0deg);
    }
    100% {
      transform: translateX(0) rotate(0deg);
    }
  }

  @keyframes wag {
    0% {
      transform: rotate(0deg);
      animation-timing-function: cubic-bezier(0.2, 0, 0.6, 1);
    }
    12% {
      transform: rotate(var(--wag-angle, 12deg));
      animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    }
    24% {
      transform: rotate(2deg);
      animation-timing-function: cubic-bezier(0.2, 0, 0.6, 1);
    }
    36% {
      transform: rotate(calc(var(--wag-angle, 12deg) * 0.85));
      animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    }
    48% {
      transform: rotate(1deg);
      animation-timing-function: cubic-bezier(0.2, 0, 0.6, 1);
    }
    58% {
      transform: rotate(calc(var(--wag-angle, 12deg) * 0.6));
      animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    }
    68% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(0deg);
    }
  }

  @keyframes float {
    0% {
      transform: translateY(0) translateX(0) rotate(0deg)
        scale(var(--float-squash-x, 1.02), var(--float-squash-y, 0.98));
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 0.33);
    }
    15% {
      transform: translateY(calc(-0.4 * var(--float-height, 6px))) translateX(var(--float-drift, 1px))
        rotate(var(--float-tilt, 1deg)) scale(1, 1);
      animation-timing-function: cubic-bezier(0.33, 0.66, 0.66, 1);
    }
    35% {
      transform: translateY(calc(-1 * var(--float-height, 6px))) translateX(0) rotate(0deg)
        scale(var(--float-stretch-x, 0.98), var(--float-stretch-y, 1.03));
      animation-timing-function: cubic-bezier(0.5, 0, 0.5, 0);
    }
    50% {
      transform: translateY(calc(-0.92 * var(--float-height, 6px))) translateX(calc(-0.5 * var(--float-drift, 1px)))
        rotate(calc(-0.5 * var(--float-tilt, 1deg))) scale(0.995, 1.01);
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 0.33);
    }
    70% {
      transform: translateY(calc(-0.3 * var(--float-height, 6px))) translateX(calc(-1 * var(--float-drift, 1px)))
        rotate(calc(-1 * var(--float-tilt, 1deg))) scale(1, 1);
      animation-timing-function: cubic-bezier(0.33, 0.66, 0.66, 1);
    }
    90% {
      transform: translateY(calc(0.05 * var(--float-height, 6px))) translateX(0) rotate(0deg)
        scale(var(--float-squash-x, 1.02), var(--float-squash-y, 0.98));
      animation-timing-function: cubic-bezier(0.33, 0, 0.66, 1);
    }
    100% {
      transform: translateY(0) translateX(0) rotate(0deg)
        scale(var(--float-squash-x, 1.02), var(--float-squash-y, 0.98));
    }
  }

  @keyframes swing {
    0% {
      transform: rotate(0deg);
      animation-timing-function: cubic-bezier(0.2, 0, 0.8, 1);
    }
    8% {
      transform: rotate(var(--swing-angle, 22deg));
      animation-timing-function: cubic-bezier(0.3, 0, 0.7, 1);
    }
    18% {
      transform: rotate(calc(-1 * var(--swing-angle, 22deg) * 0.85));
      animation-timing-function: cubic-bezier(0.3, 0, 0.7, 1);
    }
    28% {
      transform: rotate(calc(var(--swing-angle, 22deg) * 0.65));
      animation-timing-function: cubic-bezier(0.35, 0, 0.65, 1);
    }
    38% {
      transform: rotate(calc(-1 * var(--swing-angle, 22deg) * 0.45));
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    48% {
      transform: rotate(calc(var(--swing-angle, 22deg) * 0.25));
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    56% {
      transform: rotate(calc(-1 * var(--swing-angle, 22deg) * 0.1));
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    64% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(0deg);
    }
  }

  @keyframes jello {
    0% {
      transform: scale(1, 1);
      animation-timing-function: cubic-bezier(0.2, 0, 0.8, 1);
    }
    12% {
      transform: scale(var(--jello-scale-x, 1.15), calc(2 - var(--jello-scale-x, 1.15)));
      animation-timing-function: cubic-bezier(0.3, 0, 0.7, 1);
    }
    24% {
      transform: scale(calc(2 - var(--jello-scale-y, 1.12)), var(--jello-scale-y, 1.12));
      animation-timing-function: cubic-bezier(0.3, 0, 0.7, 1);
    }
    36% {
      transform: scale(
        calc(1 + (var(--jello-scale-x, 1.15) - 1) * 0.5),
        calc(2 - (1 + (var(--jello-scale-x, 1.15) - 1) * 0.5))
      );
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    48% {
      transform: scale(
        calc(2 - (1 + (var(--jello-scale-y, 1.12) - 1) * 0.3)),
        calc(1 + (var(--jello-scale-y, 1.12) - 1) * 0.3)
      );
      animation-timing-function: cubic-bezier(0.4, 0, 0.6, 1);
    }
    58% {
      transform: scale(1.02, 0.98);
      animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    }
    68% {
      transform: scale(1, 1);
    }
    100% {
      transform: scale(1, 1);
    }
  }

  /* #endregion */
`});function Hi(){return Vs||(Vs=document.querySelector("[data-fa-family]")?.getAttribute("data-fa-family")||"classic"),Vs}function gn(){return js||(js=document.querySelector("[data-fa-variant]")?.getAttribute("data-fa-variant")||"solid"),js}var Vs,js,ce=y(()=>{Vs="",js=""});function Bc(){return Jp.replace(/\/$/,"")}function Nc(){return Ys===void 0&&(Ys=document.querySelector("[data-fa-kit-code]")?.getAttribute("data-fa-kit-code")||""),Ys}var Jp,Ys,He=y(()=>{Jp=""});function Xs(t,e,i){let o="solid";return e==="chisel"&&(o="chisel-regular"),e==="etch"&&(o="etch-solid"),e==="graphite"&&(o="graphite-thin"),e==="jelly"&&(o="jelly-regular",i==="duo-regular"&&(o="jelly-duo-regular"),i==="fill-regular"&&(o="jelly-fill-regular")),e==="jelly-duo"&&(o="jelly-duo-regular"),e==="jelly-fill"&&(o="jelly-fill-regular"),e==="notdog"&&(i==="solid"&&(o="notdog-solid"),i==="duo-solid"&&(o="notdog-duo-solid")),e==="notdog-duo"&&(o="notdog-duo-solid"),e==="slab"&&((i==="solid"||i==="regular")&&(o="slab-regular"),i==="press-regular"&&(o="slab-press-regular")),e==="slab-press"&&(o="slab-press-regular"),e==="slab-duo"&&(o="slab-duo-regular"),e==="slab-press-duo"&&(o="slab-press-duo-regular"),e==="thumbprint"&&(o="thumbprint-light"),e==="utility"&&(o="utility-semibold"),e==="utility-duo"&&(o="utility-duo-semibold"),e==="utility-fill"&&(o="utility-fill-semibold"),e==="whiteboard"&&(o="whiteboard-semibold"),e==="mosaic"&&(o="mosaic-solid"),e==="pixel"&&(o="pixel-regular"),e==="vellum"&&(o="vellum-solid"),e==="classic"&&(i==="thin"&&(o="thin"),i==="light"&&(o="light"),i==="regular"&&(o="regular"),i==="solid"&&(o="solid")),e==="duotone"&&(i==="thin"&&(o="duotone-thin"),i==="light"&&(o="duotone-light"),i==="regular"&&(o="duotone-regular"),i==="solid"&&(o="duotone")),e==="sharp"&&(i==="thin"&&(o="sharp-thin"),i==="light"&&(o="sharp-light"),i==="regular"&&(o="sharp-regular"),i==="solid"&&(o="sharp-solid")),e==="sharp-duotone"&&(i==="thin"&&(o="sharp-duotone-thin"),i==="light"&&(o="sharp-duotone-light"),i==="regular"&&(o="sharp-duotone-regular"),i==="solid"&&(o="sharp-duotone-solid")),e==="brands"&&(o="brands"),o}function tm(t,e,i){let o=Xs(t,e,i),n=Bc();if(n)return`${n}/${o}/${t}.svg`;let r=Nc();return r.length>0?`https://ka-p.fontawesome.com/releases/v${qc}/svgs/${o}/${t}.svg?token=${encodeURIComponent(r)}`:`https://ka-f.fontawesome.com/releases/v${qc}/svgs/${o}/${t}.svg`}var qc,em,Uc,ze=y(()=>{ce();He();qc="7.3.0";em={name:"default",resolver:(t,e,i)=>tm(t,e||Hi(),i||gn()),mutator:(t,e)=>{if(t.hasAttribute("fill")||t.setAttribute("fill","currentColor"),e&&!t.hasAttribute("data-duotone-initialized")){let i=e.family||Hi(),{variant:o}=e;if(i==="duotone"||i==="sharp-duotone"||i==="notdog-duo"||i==="notdog"&&o==="duo-solid"||i==="jelly-duo"||i==="jelly"&&o==="duo-regular"||i==="utility-duo"||i==="slab-duo"||i==="slab-press-duo"||i==="thumbprint"){let n=[...t.querySelectorAll("path")],r=n.find(a=>!a.hasAttribute("opacity")),s=n.find(a=>a.hasAttribute("opacity"));if(!r||!s)return;if(r.setAttribute("data-duotone-primary",""),s.setAttribute("data-duotone-secondary",""),e.swapOpacity&&r&&s){let a=s.getAttribute("opacity")||"0.4";r.style.setProperty("--path-opacity",a),s.style.setProperty("--path-opacity","1")}t.setAttribute("data-duotone-initialized","")}}}},Uc=em});var Hc,We=y(()=>{Hc={}});function im(t){return`data:image/svg+xml,${encodeURIComponent(t)}`}var wr,Wc,om,Vc,Ve=y(()=>{ze();ce();We();wr={solid:{"align-center":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M352 64c0-17.7-14.3-32-32-32L128 32c-17.7 0-32 14.3-32 32s14.3 32 32 32l192 0c17.7 0 32-14.3 32-32zm96 128c0-17.7-14.3-32-32-32L32 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32zM0 448c0 17.7 14.3 32 32 32l384 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L32 416c-17.7 0-32 14.3-32 32zM352 320c0-17.7-14.3-32-32-32l-192 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l192 0c17.7 0 32-14.3 32-32z"/></svg>',"align-justify":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M448 64c0-17.7-14.3-32-32-32L32 32C14.3 32 0 46.3 0 64S14.3 96 32 96l384 0c17.7 0 32-14.3 32-32zm0 256c0-17.7-14.3-32-32-32L32 288c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32zM0 192c0 17.7 14.3 32 32 32l384 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L32 160c-17.7 0-32 14.3-32 32zM448 448c0-17.7-14.3-32-32-32L32 416c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32z"/></svg>',"align-left":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M288 64c0 17.7-14.3 32-32 32L32 96C14.3 96 0 81.7 0 64S14.3 32 32 32l224 0c17.7 0 32 14.3 32 32zm0 256c0 17.7-14.3 32-32 32L32 352c-17.7 0-32-14.3-32-32s14.3-32 32-32l224 0c17.7 0 32 14.3 32 32zM0 192c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 224c-17.7 0-32-14.3-32-32zM448 448c0 17.7-14.3 32-32 32L32 480c-17.7 0-32-14.3-32-32s14.3-32 32-32l384 0c17.7 0 32 14.3 32 32z"/></svg>',"align-right":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M448 64c0 17.7-14.3 32-32 32L192 96c-17.7 0-32-14.3-32-32s14.3-32 32-32l224 0c17.7 0 32 14.3 32 32zm0 256c0 17.7-14.3 32-32 32l-224 0c-17.7 0-32-14.3-32-32s14.3-32 32-32l224 0c17.7 0 32 14.3 32 32zM0 192c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 224c-17.7 0-32-14.3-32-32zM448 448c0 17.7-14.3 32-32 32L32 480c-17.7 0-32-14.3-32-32s14.3-32 32-32l384 0c17.7 0 32 14.3 32 32z"/></svg>',"arrow-down":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M169.4 502.6c12.5 12.5 32.8 12.5 45.3 0l160-160c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L224 402.7 224 32c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 370.7-105.4-105.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l160 160z"/></svg>',"arrow-up":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M214.6 9.4c-12.5-12.5-32.8-12.5-45.3 0l-160 160c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0L160 109.3 160 480c0 17.7 14.3 32 32 32s32-14.3 32-32l0-370.7 105.4 105.4c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3l-160-160z"/></svg>',"arrow-up-right-from-square":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M320 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l82.7 0-201.4 201.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0L448 109.3 448 192c0 17.7 14.3 32 32 32s32-14.3 32-32l0-160c0-17.7-14.3-32-32-32L320 0zM80 96C35.8 96 0 131.8 0 176L0 432c0 44.2 35.8 80 80 80l256 0c44.2 0 80-35.8 80-80l0-80c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 80c0 8.8-7.2 16-16 16L80 448c-8.8 0-16-7.2-16-16l0-256c0-8.8 7.2-16 16-16l80 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L80 96z"/></svg>',backward:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M236.3 107.1C247.9 96 265 92.9 279.7 99.2C294.4 105.5 304 120 304 136L304 272.3L476.3 107.2C487.9 96 505 92.9 519.7 99.2C534.4 105.5 544 120 544 136L544 504C544 520 534.4 534.5 519.7 540.8C505 547.1 487.9 544 476.3 532.9L304 367.7L304 504C304 520 294.4 534.5 279.7 540.8C265 547.1 247.9 544 236.3 532.9L44.3 348.9C36.5 341.3 32 330.9 32 320C32 309.1 36.5 298.7 44.3 291.1L236.3 107.1z"/></svg>',"backward-step":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M491 100.8C478.1 93.8 462.3 94.5 450 102.6L192 272.1L192 128C192 110.3 177.7 96 160 96C142.3 96 128 110.3 128 128L128 512C128 529.7 142.3 544 160 544C177.7 544 192 529.7 192 512L192 367.9L450 537.5C462.3 545.6 478 546.3 491 539.3C504 532.3 512 518.8 512 504.1L512 136.1C512 121.4 503.9 107.9 491 100.9z"/></svg>',bars:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.3.1 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free (Icons: CC BY 4.0, Fonts: SIL OFL 1.1, Code: MIT License) Copyright 2026 Fonticons, Inc. --><path d="M0 96C0 78.3 14.3 64 32 64l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 128C14.3 128 0 113.7 0 96zM0 256c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 288c-17.7 0-32-14.3-32-32zM448 416c0 17.7-14.3 32-32 32L32 448c-17.7 0-32-14.3-32-32s14.3-32 32-32l384 0c17.7 0 32 14.3 32 32z"/></svg>',"angles-left":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M77.3 256 214.7 118.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0l-160 160c-12.5 12.5-12.5 32.8 0 45.3l160 160c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L77.3 256zm192 0L406.7 118.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0l-160 160c-12.5 12.5-12.5 32.8 0 45.3l160 160c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L269.3 256z"/></svg>',"angles-right":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M434.7 256 297.3 118.6c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0l160 160c12.5 12.5 12.5 32.8 0 45.3l-160 160c-12.5 12.5-32.8 12.5-45.3 0s-12.5-32.8 0-45.3L434.7 256zm-192 0L105.3 118.6c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0l160 160c12.5 12.5 12.5 32.8 0 45.3l-160 160c-12.5 12.5-32.8 12.5-45.3 0s-12.5-32.8 0-45.3L242.7 256z"/></svg>',bold:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M32 32C14.3 32 0 46.3 0 64S14.3 96 32 96l32 0 0 320-32 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l224 0c70.7 0 128-57.3 128-128 0-46.5-24.8-87.3-62-109.7 18.7-22.3 30-51 30-82.3 0-70.7-57.3-128-128-128L32 32zM288 160c0 35.3-28.7 64-64 64l-96 0 0-128 96 0c35.3 0 64 28.7 64 64zM128 416l0-128 128 0c35.3 0 64 28.7 64 64s-28.7 64-64 64l-128 0z"/></svg>',check:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M434.8 70.1c14.3 10.4 17.5 30.4 7.1 44.7l-256 352c-5.5 7.6-14 12.3-23.4 13.1s-18.5-2.7-25.1-9.3l-128-128c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0l101.5 101.5 234-321.7c10.4-14.3 30.4-17.5 44.7-7.1z"/></svg>',"chevron-down":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M201.4 406.6c12.5 12.5 32.8 12.5 45.3 0l192-192c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L224 338.7 54.6 169.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l192 192z"/></svg>',"chevron-left":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M9.4 233.4c-12.5 12.5-12.5 32.8 0 45.3l192 192c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L77.3 256 246.6 86.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0l-192 192z"/></svg>',"chevron-right":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M311.1 233.4c12.5 12.5 12.5 32.8 0 45.3l-192 192c-12.5 12.5-32.8 12.5-45.3 0s-12.5-32.8 0-45.3L243.2 256 73.9 86.6c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0l192 192z"/></svg>',circle:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M0 256a256 256 0 1 1 512 0 256 256 0 1 1 -512 0z"/></svg>',"closed-captioning":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M64 192C64 156.7 92.7 128 128 128L512 128C547.3 128 576 156.7 576 192L576 448C576 483.3 547.3 512 512 512L128 512C92.7 512 64 483.3 64 448L64 192zM216 272L248 272C252.4 272 256 275.6 256 280C256 293.3 266.7 304 280 304C293.3 304 304 293.3 304 280C304 249.1 278.9 224 248 224L216 224C185.1 224 160 249.1 160 280L160 360C160 390.9 185.1 416 216 416L248 416C278.9 416 304 390.9 304 360C304 346.7 293.3 336 280 336C266.7 336 256 346.7 256 360C256 364.4 252.4 368 248 368L216 368C211.6 368 208 364.4 208 360L208 280C208 275.6 211.6 272 216 272zM384 280C384 275.6 387.6 272 392 272L424 272C428.4 272 432 275.6 432 280C432 293.3 442.7 304 456 304C469.3 304 480 293.3 480 280C480 249.1 454.9 224 424 224L392 224C361.1 224 336 249.1 336 280L336 360C336 390.9 361.1 416 392 416L424 416C454.9 416 480 390.9 480 360C480 346.7 469.3 336 456 336C442.7 336 432 346.7 432 360C432 364.4 428.4 368 424 368L392 368C387.6 368 384 364.4 384 360L384 280z"/></svg>',"closed-captioning-slash":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M39 39.1C48.4 29.7 63.6 29.7 72.9 39.1L161.8 128L512 128C547.3 128 576 156.7 576 192L576 448C576 473.5 561.1 495.4 539.6 505.8L601 567.1C610.4 576.5 610.4 591.7 601 601C591.6 610.3 576.4 610.4 567.1 601L39 73.1C29.7 63.7 29.7 48.5 39 39.1zM384 350.1L384 279.9C384 275.5 387.6 271.9 392 271.9L424 271.9C428.4 271.9 432 275.5 432 279.9C432 293.2 442.7 303.9 456 303.9C469.3 303.9 480 293.2 480 279.9C480 249 454.9 223.9 424 223.9L392 223.9C361.1 223.9 336 249 336 279.9L336 302.1L384 350.1zM445.5 411.6C465.7 403.2 480 383.2 480 359.9C480 346.6 469.3 335.9 456 335.9C442.7 335.9 432 346.6 432 359.9C432 364.3 428.4 367.9 424 367.9L401.8 367.9L445.5 411.6zM162.3 264.1C160.8 269.1 160 274.5 160 280L160 360C160 390.9 185.1 416 216 416L248 416C266.1 416 282.1 407.5 292.4 394.2L410.2 512L128 512C92.7 512 64 483.3 64 448L64 192C64 184.2 65.4 176.7 68 169.8L162.3 264.1zM256.1 357.9C256 358.6 256 359.3 256 360C256 364.4 252.4 368 248 368L216 368C211.6 368 208 364.4 208 360L208 309.8L256.1 357.9z"/></svg>',code:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M360.8 1.2c-17-4.9-34.7 5-39.6 22l-128 448c-4.9 17 5 34.7 22 39.6s34.7-5 39.6-22l128-448c4.9-17-5-34.7-22-39.6zm64.6 136.1c-12.5 12.5-12.5 32.8 0 45.3l73.4 73.4-73.4 73.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0l96-96c12.5-12.5 12.5-32.8 0-45.3l-96-96c-12.5-12.5-32.8-12.5-45.3 0zm-274.7 0c-12.5-12.5-32.8-12.5-45.3 0l-96 96c-12.5 12.5-12.5 32.8 0 45.3l96 96c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L77.3 256 150.6 182.6c12.5-12.5 12.5-32.8 0-45.3z"/></svg>',compress:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M160 64c0-17.7-14.3-32-32-32S96 46.3 96 64l0 64-64 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l96 0c17.7 0 32-14.3 32-32l0-96zM32 320c-17.7 0-32 14.3-32 32s14.3 32 32 32l64 0 0 64c0 17.7 14.3 32 32 32s32-14.3 32-32l0-96c0-17.7-14.3-32-32-32l-96 0zM352 64c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 96c0 17.7 14.3 32 32 32l96 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-64 0 0-64zM320 320c-17.7 0-32 14.3-32 32l0 96c0 17.7 14.3 32 32 32s32-14.3 32-32l0-64 64 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-96 0z"/></svg>',ellipsis:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.3.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M96 320C96 289.1 121.1 264 152 264C182.9 264 208 289.1 208 320C208 350.9 182.9 376 152 376C121.1 376 96 350.9 96 320zM264 320C264 289.1 289.1 264 320 264C350.9 264 376 289.1 376 320C376 350.9 350.9 376 320 376C289.1 376 264 350.9 264 320zM488 264C518.9 264 544 289.1 544 320C544 350.9 518.9 376 488 376C457.1 376 432 350.9 432 320C432 289.1 457.1 264 488 264z"/></svg>',"ellipsis-vertical":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M320 208C289.1 208 264 182.9 264 152C264 121.1 289.1 96 320 96C350.9 96 376 121.1 376 152C376 182.9 350.9 208 320 208zM320 432C350.9 432 376 457.1 376 488C376 518.9 350.9 544 320 544C289.1 544 264 518.9 264 488C264 457.1 289.1 432 320 432zM376 320C376 350.9 350.9 376 320 376C289.1 376 264 350.9 264 320C264 289.1 289.1 264 320 264C350.9 264 376 289.1 376 320z"/></svg>',eraser:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M178.5 416l123 0 65.3-65.3-173.5-173.5-126.7 126.7 112 112zM224 480l-45.5 0c-17 0-33.3-6.7-45.3-18.7L17 345C6.1 334.1 0 319.4 0 304s6.1-30.1 17-41L263 17C273.9 6.1 288.6 0 304 0s30.1 6.1 41 17L527 199c10.9 10.9 17 25.6 17 41s-6.1 30.1-17 41l-135 135 120 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-288 0z"/></svg>',expand:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 96C110.3 96 96 110.3 96 128L96 224C96 241.7 110.3 256 128 256C145.7 256 160 241.7 160 224L160 160L224 160C241.7 160 256 145.7 256 128C256 110.3 241.7 96 224 96L128 96zM160 416C160 398.3 145.7 384 128 384C110.3 384 96 398.3 96 416L96 512C96 529.7 110.3 544 128 544L224 544C241.7 544 256 529.7 256 512C256 494.3 241.7 480 224 480L160 480L160 416zM416 96C398.3 96 384 110.3 384 128C384 145.7 398.3 160 416 160L480 160L480 224C480 241.7 494.3 256 512 256C529.7 256 544 241.7 544 224L544 128C544 110.3 529.7 96 512 96L416 96zM544 416C544 398.3 529.7 384 512 384C494.3 384 480 398.3 480 416L480 480L416 480C398.3 480 384 494.3 384 512C384 529.7 398.3 544 416 544L512 544C529.7 544 544 529.7 544 512L544 416z"/></svg>',eyedropper:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M341.6 29.2l-101.6 101.6-9.4-9.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l160 160c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3l-9.4-9.4 101.6-101.6c39-39 39-102.2 0-141.1s-102.2-39-141.1 0zM55.4 323.3c-15 15-23.4 35.4-23.4 56.6l0 42.4-26.6 39.9c-8.5 12.7-6.8 29.6 4 40.4s27.7 12.5 40.4 4l39.9-26.6 42.4 0c21.2 0 41.6-8.4 56.6-23.4l109.4-109.4-45.3-45.3-109.4 109.4c-3 3-7.1 4.7-11.3 4.7l-36.1 0 0-36.1c0-4.2 1.7-8.3 4.7-11.3l109.4-109.4-45.3-45.3-109.4 109.4z"/></svg>',"fill-drip":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M309.7 71.6l-64.4 64.4 33.4 33.4c12.5 12.5 12.5 32.8 0 45.3s-32.8 12.5-45.3 0l-33.4-33.4-96.4 96.4c-2.9 2.9-5.1 6.5-6.3 10.3l321.5 0 53.7-53.7c4.9-4.9 7.6-11.5 7.6-18.3s-2.7-13.5-7.6-18.3L346.3 71.6C341.5 66.7 334.9 64 328 64s-13.5 2.7-18.3 7.6zM58.3 232.4l96.4-96.4-49.4-49.4c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0L200 90.7 264.4 26.3C281.3 9.5 304.1 0 328 0s46.7 9.5 63.6 26.3L517.7 152.4C534.5 169.3 544 192.1 544 216s-9.5 46.7-26.3 63.6L311.6 485.7C294.7 502.5 271.9 512 248 512s-46.7-9.5-63.6-26.3L58.3 359.6C41.5 342.7 32 319.9 32 296s9.5-46.7 26.3-63.6zM512 544c-35.3 0-64-28.7-64-64 0-25.2 32.6-79.6 51.2-108.7 6-9.4 19.5-9.4 25.5 0 18.7 29.1 51.2 83.5 51.2 108.7 0 35.3-28.7 64-64 64z"/></svg>',film:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 96C0 60.7 28.7 32 64 32l320 0c35.3 0 64 28.7 64 64l0 320c0 35.3-28.7 64-64 64L64 480c-35.3 0-64-28.7-64-64L0 96zM48 368l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0c-8.8 0-16 7.2-16 16zm304-16c-8.8 0-16 7.2-16 16l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0zM48 240l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0c-8.8 0-16 7.2-16 16zm304-16c-8.8 0-16 7.2-16 16l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0zM48 112l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16L64 96c-8.8 0-16 7.2-16 16zM352 96c-8.8 0-16 7.2-16 16l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0z"/></svg>',filter:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M32 64C19.1 64 7.4 71.8 2.4 83.8S.2 109.5 9.4 118.6L192 301.3 192 416c0 8.5 3.4 16.6 9.4 22.6l64 64c9.2 9.2 22.9 11.9 34.9 6.9S320 492.9 320 480l0-178.7 182.6-182.6c9.2-9.2 11.9-22.9 6.9-34.9S492.9 64 480 64L32 64z"/></svg>',font:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M285.1 50.7C279.9 39.3 268.5 32 256 32s-23.9 7.3-29.1 18.7L59.5 416 48 416c-17.7 0-32 14.3-32 32s14.3 32 32 32l88 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-6.1 0 22-48 208.3 0 22 48-6.1 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l88 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-11.5 0-167.4-365.3zM330.8 304L181.2 304 256 140.8 330.8 304z"/></svg>',forward:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M403.7 107.1C392.1 96 375 92.9 360.3 99.2C345.6 105.5 336 120 336 136L336 272.3L163.7 107.2C152.1 96 135 92.9 120.3 99.2C105.6 105.5 96 120 96 136L96 504C96 520 105.6 534.5 120.3 540.8C135 547.1 152.1 544 163.7 532.9L336 367.7L336 504C336 520 345.6 534.5 360.3 540.8C375 547.1 392.1 544 403.7 532.9L595.7 348.9C603.6 341.4 608 330.9 608 320C608 309.1 603.5 298.7 595.7 291.1L403.7 107.1z"/></svg>',file:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M192 64C156.7 64 128 92.7 128 128L128 512C128 547.3 156.7 576 192 576L448 576C483.3 576 512 547.3 512 512L512 234.5C512 217.5 505.3 201.2 493.3 189.2L386.7 82.7C374.7 70.7 358.5 64 341.5 64L192 64zM453.5 240L360 240C346.7 240 336 229.3 336 216L336 122.5L453.5 240z"/></svg>',"file-audio":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM389.8 307.7C380.7 301.4 368.3 303.6 362 312.7C355.7 321.8 357.9 334.2 367 340.5C390.9 357.2 406.4 384.8 406.4 416C406.4 447.2 390.8 474.9 367 491.5C357.9 497.8 355.7 510.3 362 519.3C368.3 528.3 380.8 530.6 389.8 524.3C423.9 500.5 446.4 460.8 446.4 416C446.4 371.2 424 331.5 389.8 307.7zM208 376C199.2 376 192 383.2 192 392L192 440C192 448.8 199.2 456 208 456L232 456L259.2 490C262.2 493.8 266.8 496 271.7 496L272 496C280.8 496 288 488.8 288 480L288 352C288 343.2 280.8 336 272 336L271.7 336C266.8 336 262.2 338.2 259.2 342L232 376L208 376zM336 448.2C336 458.9 346.5 466.4 354.9 459.8C367.8 449.5 376 433.7 376 416C376 398.3 367.8 382.5 354.9 372.2C346.5 365.5 336 373.1 336 383.8L336 448.3z"/></svg>',"file-code":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM282.2 359.6C290.8 349.5 289.7 334.4 279.6 325.8C269.5 317.2 254.4 318.3 245.8 328.4L197.8 384.4C190.1 393.4 190.1 406.6 197.8 415.6L245.8 471.6C254.4 481.7 269.6 482.8 279.6 474.2C289.6 465.6 290.8 450.4 282.2 440.4L247.6 400L282.2 359.6zM394.2 328.4C385.6 318.3 370.4 317.2 360.4 325.8C350.4 334.4 349.2 349.6 357.8 359.6L392.4 400L357.8 440.4C349.2 450.5 350.3 465.6 360.4 474.2C370.5 482.8 385.6 481.7 394.2 471.6L442.2 415.6C449.9 406.6 449.9 393.4 442.2 384.4L394.2 328.4z"/></svg>',"file-excel":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM292 330.7C284.6 319.7 269.7 316.7 258.7 324C247.7 331.3 244.7 346.3 252 357.3L291.2 416L252 474.7C244.6 485.7 247.6 500.6 258.7 508C269.8 515.4 284.6 512.4 292 501.3L320 459.3L348 501.3C355.4 512.3 370.3 515.3 381.3 508C392.3 500.7 395.3 485.7 388 474.7L348.8 416L388 357.3C395.4 346.3 392.4 331.4 381.3 324C370.2 316.6 355.4 319.6 348 330.7L320 372.7L292 330.7z"/></svg>',"file-image":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM256 320C256 302.3 241.7 288 224 288C206.3 288 192 302.3 192 320C192 337.7 206.3 352 224 352C241.7 352 256 337.7 256 320zM220.6 512L419.4 512C435.2 512 448 499.2 448 483.4C448 476.1 445.2 469 440.1 463.7L343.3 361.9C337.3 355.6 328.9 352 320.1 352L319.8 352C311 352 302.7 355.6 296.6 361.9L199.9 463.7C194.8 469 192 476.1 192 483.4C192 499.2 204.8 512 220.6 512z"/></svg>',"file-pdf":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 64C92.7 64 64 92.7 64 128L64 512C64 547.3 92.7 576 128 576L208 576L208 464C208 428.7 236.7 400 272 400L448 400L448 234.5C448 217.5 441.3 201.2 429.3 189.2L322.7 82.7C310.7 70.7 294.5 64 277.5 64L128 64zM389.5 240L296 240C282.7 240 272 229.3 272 216L272 122.5L389.5 240zM272 444C261 444 252 453 252 464L252 592C252 603 261 612 272 612C283 612 292 603 292 592L292 564L304 564C337.1 564 364 537.1 364 504C364 470.9 337.1 444 304 444L272 444zM304 524L292 524L292 484L304 484C315 484 324 493 324 504C324 515 315 524 304 524zM400 444C389 444 380 453 380 464L380 592C380 603 389 612 400 612L432 612C460.7 612 484 588.7 484 560L484 496C484 467.3 460.7 444 432 444L400 444zM420 572L420 484L432 484C438.6 484 444 489.4 444 496L444 560C444 566.6 438.6 572 432 572L420 572zM508 464L508 592C508 603 517 612 528 612C539 612 548 603 548 592L548 548L576 548C587 548 596 539 596 528C596 517 587 508 576 508L548 508L548 484L576 484C587 484 596 475 596 464C596 453 587 444 576 444L528 444C517 444 508 453 508 464z"/></svg>',"file-powerpoint":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM280 320C266.7 320 256 330.7 256 344L256 488C256 501.3 266.7 512 280 512C293.3 512 304 501.3 304 488L304 464L328 464C367.8 464 400 431.8 400 392C400 352.2 367.8 320 328 320L280 320zM328 416L304 416L304 368L328 368C341.3 368 352 378.7 352 392C352 405.3 341.3 416 328 416z"/></svg>',"file-video":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM208 368L208 464C208 481.7 222.3 496 240 496L336 496C353.7 496 368 481.7 368 464L368 440L403 475C406.2 478.2 410.5 480 415 480C424.4 480 432 472.4 432 463L432 368.9C432 359.5 424.4 351.9 415 351.9C410.5 351.9 406.2 353.7 403 356.9L368 391.9L368 367.9C368 350.2 353.7 335.9 336 335.9L240 335.9C222.3 335.9 208 350.2 208 367.9z"/></svg>',"file-word":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM263.4 338.8C260.5 325.9 247.7 317.7 234.8 320.6C221.9 323.5 213.7 336.3 216.6 349.2L248.6 493.2C250.9 503.7 260 511.4 270.8 512C281.6 512.6 291.4 505.9 294.8 495.6L320 419.9L345.2 495.6C348.6 505.8 358.4 512.5 369.2 512C380 511.5 389.1 503.8 391.4 493.2L423.4 349.2C426.3 336.3 418.1 323.4 405.2 320.6C392.3 317.8 379.4 325.9 376.6 338.8L363.4 398.2L342.8 336.4C339.5 326.6 330.4 320 320 320C309.6 320 300.5 326.6 297.2 336.4L276.6 398.2L263.4 338.8z"/></svg>',"file-zipper":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 128C128 92.7 156.7 64 192 64L341.5 64C358.5 64 374.8 70.7 386.8 82.7L493.3 189.3C505.3 201.3 512 217.6 512 234.6L512 512C512 547.3 483.3 576 448 576L192 576C156.7 576 128 547.3 128 512L128 128zM336 122.5L336 216C336 229.3 346.7 240 360 240L453.5 240L336 122.5zM192 136C192 149.3 202.7 160 216 160L264 160C277.3 160 288 149.3 288 136C288 122.7 277.3 112 264 112L216 112C202.7 112 192 122.7 192 136zM192 232C192 245.3 202.7 256 216 256L264 256C277.3 256 288 245.3 288 232C288 218.7 277.3 208 264 208L216 208C202.7 208 192 218.7 192 232zM256 304L224 304C206.3 304 192 318.3 192 336L192 384C192 410.5 213.5 432 240 432C266.5 432 288 410.5 288 384L288 336C288 318.3 273.7 304 256 304zM240 368C248.8 368 256 375.2 256 384C256 392.8 248.8 400 240 400C231.2 400 224 392.8 224 384C224 375.2 231.2 368 240 368z"/></svg>',"forward-step":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M21 36.8c12.9-7 28.7-6.3 41 1.8L320 208.1 320 64c0-17.7 14.3-32 32-32s32 14.3 32 32l0 384c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-144.1-258 169.6c-12.3 8.1-28 8.8-41 1.8S0 454.7 0 440L0 72C0 57.3 8.1 43.8 21 36.8z"/></svg>',gauge:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 256a256 256 0 1 1 512 0 256 256 0 1 1 -512 0zm320 96c0-26.9-16.5-49.9-40-59.3L280 120c0-13.3-10.7-24-24-24s-24 10.7-24 24l0 172.7c-23.5 9.5-40 32.5-40 59.3 0 35.3 28.7 64 64 64s64-28.7 64-64zM144 176a32 32 0 1 0 0-64 32 32 0 1 0 0 64zm-16 80a32 32 0 1 0 -64 0 32 32 0 1 0 64 0zm288 32a32 32 0 1 0 0-64 32 32 0 1 0 0 64zM400 144a32 32 0 1 0 -64 0 32 32 0 1 0 64 0z"/></svg>',gear:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M259.1 73.5C262.1 58.7 275.2 48 290.4 48L350.2 48C365.4 48 378.5 58.7 381.5 73.5L396 143.5C410.1 149.5 423.3 157.2 435.3 166.3L503.1 143.8C517.5 139 533.3 145 540.9 158.2L570.8 210C578.4 223.2 575.7 239.8 564.3 249.9L511 297.3C511.9 304.7 512.3 312.3 512.3 320C512.3 327.7 511.8 335.3 511 342.7L564.4 390.2C575.8 400.3 578.4 417 570.9 430.1L541 481.9C533.4 495 517.6 501.1 503.2 496.3L435.4 473.8C423.3 482.9 410.1 490.5 396.1 496.6L381.7 566.5C378.6 581.4 365.5 592 350.4 592L290.6 592C275.4 592 262.3 581.3 259.3 566.5L244.9 496.6C230.8 490.6 217.7 482.9 205.6 473.8L137.5 496.3C123.1 501.1 107.3 495.1 99.7 481.9L69.8 430.1C62.2 416.9 64.9 400.3 76.3 390.2L129.7 342.7C128.8 335.3 128.4 327.7 128.4 320C128.4 312.3 128.9 304.7 129.7 297.3L76.3 249.8C64.9 239.7 62.3 223 69.8 209.9L99.7 158.1C107.3 144.9 123.1 138.9 137.5 143.7L205.3 166.2C217.4 157.1 230.6 149.5 244.6 143.4L259.1 73.5zM320.3 400C364.5 399.8 400.2 363.9 400 319.7C399.8 275.5 363.9 239.8 319.7 240C275.5 240.2 239.8 276.1 240 320.3C240.2 364.5 276.1 400.2 320.3 400z"/></svg>',"grip-lines":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M32 288c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L32 288zm0-128c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L32 160z"/></svg>',"grip-vertical":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M128 40c0-22.1-17.9-40-40-40L40 0C17.9 0 0 17.9 0 40L0 88c0 22.1 17.9 40 40 40l48 0c22.1 0 40-17.9 40-40l0-48zm0 192c0-22.1-17.9-40-40-40l-48 0c-22.1 0-40 17.9-40 40l0 48c0 22.1 17.9 40 40 40l48 0c22.1 0 40-17.9 40-40l0-48zM0 424l0 48c0 22.1 17.9 40 40 40l48 0c22.1 0 40-17.9 40-40l0-48c0-22.1-17.9-40-40-40l-48 0c-22.1 0-40 17.9-40 40zM320 40c0-22.1-17.9-40-40-40L232 0c-22.1 0-40 17.9-40 40l0 48c0 22.1 17.9 40 40 40l48 0c22.1 0 40-17.9 40-40l0-48zM192 232l0 48c0 22.1 17.9 40 40 40l48 0c22.1 0 40-17.9 40-40l0-48c0-22.1-17.9-40-40-40l-48 0c-22.1 0-40 17.9-40 40zM320 424c0-22.1-17.9-40-40-40l-48 0c-22.1 0-40 17.9-40 40l0 48c0 22.1 17.9 40 40 40l48 0c22.1 0 40-17.9 40-40l0-48z"/></svg>',heading:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 64C0 46.3 14.3 32 32 32l96 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-16 0 0 112 224 0 0-112-16 0c-17.7 0-32-14.3-32-32s14.3-32 32-32l96 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-16 0 0 320 16 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-96 0c-17.7 0-32-14.3-32-32s14.3-32 32-32l16 0 0-144-224 0 0 144 16 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-96 0c-17.7 0-32-14.3-32-32s14.3-32 32-32l16 0 0-320-16 0C14.3 96 0 81.7 0 64z"/></svg>',highlighter:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M315 315L473.4 99.9 444.1 70.6 229 229 315 315zm-187 5l0 0 0-71.7c0-15.3 7.2-29.6 19.5-38.6L420.6 8.4C428 2.9 437 0 446.2 0 457.6 0 468.5 4.5 476.6 12.6l54.8 54.8c8.1 8.1 12.6 19 12.6 30.5 0 9.2-2.9 18.2-8.4 25.6L334.4 396.5c-9 12.3-23.4 19.5-38.6 19.5l-71.7 0-25.4 25.4c-12.5 12.5-32.8 12.5-45.3 0l-50.7-50.7c-12.5-12.5-12.5-32.8 0-45.3L128 320zM7 466.3l51.7-51.7 70.6 70.6-19.7 19.7c-4.5 4.5-10.6 7-17 7L24 512c-13.3 0-24-10.7-24-24l0-4.7c0-6.4 2.5-12.5 7-17z"/></svg>',image:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M64 32C28.7 32 0 60.7 0 96L0 416c0 35.3 28.7 64 64 64l320 0c35.3 0 64-28.7 64-64l0-320c0-35.3-28.7-64-64-64L64 32zm64 80a48 48 0 1 1 0 96 48 48 0 1 1 0-96zM272 224c8.4 0 16.1 4.4 20.5 11.5l88 144c4.5 7.4 4.7 16.7 .5 24.3S368.7 416 360 416L88 416c-8.9 0-17.2-5-21.3-12.9s-3.5-17.5 1.6-24.8l56-80c4.5-6.4 11.8-10.2 19.7-10.2s15.2 3.8 19.7 10.2l26.4 37.8 61.4-100.5c4.4-7.1 12.1-11.5 20.5-11.5z"/></svg>',indent:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 64C0 46.3 14.3 32 32 32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 96C14.3 96 0 81.7 0 64zM192 192c0-17.7 14.3-32 32-32l192 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-192 0c-17.7 0-32-14.3-32-32zm32 96l192 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-192 0c-17.7 0-32-14.3-32-32s14.3-32 32-32zM0 448c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 480c-17.7 0-32-14.3-32-32zM127.8 268.6L25.8 347.9C15.3 356.1 0 348.6 0 335.3L0 176.7c0-13.3 15.3-20.8 25.8-12.6l101.9 79.3c8.2 6.4 8.2 18.9 0 25.3z"/></svg>',indeterminate:'<svg part="indeterminate-icon" class="icon" viewBox="0 0 16 16"><g stroke="none" stroke-width="1" fill="none" fill-rule="evenodd" stroke-linecap="round"><g stroke="currentColor" stroke-width="2"><g transform="translate(2.285714 6.857143)"><path d="M10.2857143,1.14285714 L1.14285714,1.14285714"/></g></g></g></svg>',italic:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M128 64c0-17.7 14.3-32 32-32l192 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-58.7 0-133.3 320 64 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 480c-17.7 0-32-14.3-32-32s14.3-32 32-32l58.7 0 133.3-320-64 0c-17.7 0-32-14.3-32-32z"/></svg>',link:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M419.5 96c-16.6 0-32.7 4.5-46.8 12.7-15.8-16-34.2-29.4-54.5-39.5 28.2-24 64.1-37.2 101.3-37.2 86.4 0 156.5 70 156.5 156.5 0 41.5-16.5 81.3-45.8 110.6l-71.1 71.1c-29.3 29.3-69.1 45.8-110.6 45.8-86.4 0-156.5-70-156.5-156.5 0-1.5 0-3 .1-4.5 .5-17.7 15.2-31.6 32.9-31.1s31.6 15.2 31.1 32.9c0 .9 0 1.8 0 2.6 0 51.1 41.4 92.5 92.5 92.5 24.5 0 48-9.7 65.4-27.1l71.1-71.1c17.3-17.3 27.1-40.9 27.1-65.4 0-51.1-41.4-92.5-92.5-92.5zM275.2 173.3c-1.9-.8-3.8-1.9-5.5-3.1-12.6-6.5-27-10.2-42.1-10.2-24.5 0-48 9.7-65.4 27.1L91.1 258.2c-17.3 17.3-27.1 40.9-27.1 65.4 0 51.1 41.4 92.5 92.5 92.5 16.5 0 32.6-4.4 46.7-12.6 15.8 16 34.2 29.4 54.6 39.5-28.2 23.9-64 37.2-101.3 37.2-86.4 0-156.5-70-156.5-156.5 0-41.5 16.5-81.3 45.8-110.6l71.1-71.1c29.3-29.3 69.1-45.8 110.6-45.8 86.6 0 156.5 70.6 156.5 156.9 0 1.3 0 2.6 0 3.9-.4 17.7-15.1 31.6-32.8 31.2s-31.6-15.1-31.2-32.8c0-.8 0-1.5 0-2.3 0-33.7-18-63.3-44.8-79.6z"/></svg>',"link-slash":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M41-24.9c-9.4-9.4-24.6-9.4-33.9 0S-2.3-.3 7 9.1l528 528c9.4 9.4 24.6 9.4 33.9 0s9.4-24.6 0-33.9l-122-122c4.2-3.4 8.3-7.1 12.1-10.9l71.1-71.1c29.3-29.3 45.8-69.1 45.8-110.6 0-86.4-70-156.5-156.5-156.5-37.3 0-73.1 13.3-101.3 37.2 20.3 10.1 38.7 23.5 54.5 39.5 14.1-8.3 30.2-12.7 46.8-12.7 51.1 0 92.5 41.4 92.5 92.5 0 24.5-9.7 48-27.1 65.4l-71.1 71.1c-3.9 3.9-8.1 7.4-12.6 10.5l-47.5-47.5c16.5-.9 29.7-14.4 30.2-31.1 0-1.3 0-2.6 0-3.9 0-86.3-69.9-156.9-156.5-156.9-19.2 0-37.9 3.5-55.5 10.2L41-24.9zM225.9 160c.6 0 1.1 0 1.7 0 15.1 0 29.5 3.7 42.1 10.2 1.8 1.2 3.6 2.3 5.5 3.1 26.8 16.3 44.8 45.9 44.8 79.6 0 .4 0 .8 0 1.2L225.9 160zM346.2 416L192 261.8c1.2 84.6 69.6 152.9 154.1 154.1zM139.7 209.5l-45.3-45.3-48.6 48.6c-29.3 29.3-45.8 69.1-45.8 110.6 0 86.4 70 156.5 156.5 156.5 37.2 0 73.1-13.3 101.3-37.2-20.3-10.1-38.8-23.5-54.6-39.5-14 8.2-30.1 12.6-46.7 12.6-51.1 0-92.5-41.4-92.5-92.5 0-24.5 9.7-48 27.1-65.4l48.6-48.6z"/></svg>',"list-ol":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 72C0 58.8 10.7 48 24 48l48 0c13.3 0 24 10.7 24 24l0 104 24 0c13.3 0 24 10.7 24 24s-10.7 24-24 24l-96 0c-13.3 0-24-10.7-24-24s10.7-24 24-24l24 0 0-80-24 0C10.7 96 0 85.3 0 72zM30.4 301.2C41.8 292.6 55.7 288 70 288l4.9 0c33.7 0 61.1 27.4 61.1 61.1 0 19.6-9.4 37.9-25.2 49.4l-24 17.5 33.2 0c13.3 0 24 10.7 24 24s-10.7 24-24 24l-90.7 0C13.1 464 0 450.9 0 434.7 0 425.3 4.5 416.5 12.1 411l70.5-51.3c3.4-2.5 5.4-6.4 5.4-10.6 0-7.2-5.9-13.1-13.1-13.1L70 336c-3.9 0-7.7 1.3-10.8 3.6L38.4 355.2c-10.6 8-25.6 5.8-33.6-4.8S-1 324.8 9.6 316.8l20.8-15.6zM224 64l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-256 0c-17.7 0-32-14.3-32-32s14.3-32 32-32zm0 160l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-256 0c-17.7 0-32-14.3-32-32s14.3-32 32-32zm0 160l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-256 0c-17.7 0-32-14.3-32-32s14.3-32 32-32z"/></svg>',"list-ul":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M48 144a48 48 0 1 0 0-96 48 48 0 1 0 0 96zM192 64c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L192 64zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zM48 464a48 48 0 1 0 0-96 48 48 0 1 0 0 96zM96 256a48 48 0 1 0 -96 0 48 48 0 1 0 96 0z"/></svg>',"magnifying-glass":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M416 208c0 45.9-14.9 88.3-40 122.7L502.6 457.4c12.5 12.5 12.5 32.8 0 45.3s-32.8 12.5-45.3 0L330.7 376C296.3 401.1 253.9 416 208 416 93.1 416 0 322.9 0 208S93.1 0 208 0 416 93.1 416 208zM208 352a144 144 0 1 0 0-288 144 144 0 1 0 0 288z"/></svg>',"magnifying-glass-minus":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.3.1 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free (Icons: CC BY 4.0, Fonts: SIL OFL 1.1, Code: MIT License) Copyright 2026 Fonticons, Inc. --><path d="M416 208c0 45.9-14.9 88.3-40 122.7L502.6 457.4c12.5 12.5 12.5 32.8 0 45.3s-32.8 12.5-45.3 0L330.7 376C296.3 401.1 253.9 416 208 416 93.1 416 0 322.9 0 208S93.1 0 208 0 416 93.1 416 208zM136 184c-13.3 0-24 10.7-24 24s10.7 24 24 24l144 0c13.3 0 24-10.7 24-24s-10.7-24-24-24l-144 0z"/></svg>',"magnifying-glass-plus":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.3.1 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free (Icons: CC BY 4.0, Fonts: SIL OFL 1.1, Code: MIT License) Copyright 2026 Fonticons, Inc. --><path d="M416 208c0 45.9-14.9 88.3-40 122.7L502.6 457.4c12.5 12.5 12.5 32.8 0 45.3s-32.8 12.5-45.3 0L330.7 376C296.3 401.1 253.9 416 208 416 93.1 416 0 322.9 0 208S93.1 0 208 0 416 93.1 416 208zM208 112c-13.3 0-24 10.7-24 24l0 48-48 0c-13.3 0-24 10.7-24 24s10.7 24 24 24l48 0 0 48c0 13.3 10.7 24 24 24s24-10.7 24-24l0-48 48 0c13.3 0 24-10.7 24-24s-10.7-24-24-24l-48 0 0-48c0-13.3-10.7-24-24-24z"/></svg>',minus:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M0 256c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 288c-17.7 0-32-14.3-32-32z"/></svg>',outdent:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M.4 64c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-384 0C14.8 96 .4 81.7 .4 64zm192 128c0-17.7 14.3-32 32-32l192 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-192 0c-17.7 0-32-14.3-32-32zm32 96l192 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-192 0c-17.7 0-32-14.3-32-32s14.3-32 32-32zM.4 448c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-384 0c-17.7 0-32-14.3-32-32zM.7 268.6c-8.2-6.4-8.2-18.9 0-25.3l101.9-79.3c10.5-8.2 25.8-.7 25.8 12.6l0 158.6c0 13.3-15.3 20.8-25.8 12.6L.7 268.6z"/></svg>',palette:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M512 256c0 .9 0 1.8 0 2.7-.4 36.5-33.6 61.3-70.1 61.3L344 320c-26.5 0-48 21.5-48 48 0 3.4 .4 6.7 1 9.9 2.1 10.2 6.5 20 10.8 29.9 6.1 13.8 12.1 27.5 12.1 42 0 31.8-21.6 60.7-53.4 62-3.5 .1-7 .2-10.6 .2-141.4 0-256-114.6-256-256S114.6 0 256 0 512 114.6 512 256zM128 288a32 32 0 1 0 -64 0 32 32 0 1 0 64 0zm0-96a32 32 0 1 0 0-64 32 32 0 1 0 0 64zM288 96a32 32 0 1 0 -64 0 32 32 0 1 0 64 0zm96 96a32 32 0 1 0 0-64 32 32 0 1 0 0 64z"/></svg>',paragraph:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M160 0L416 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-32 0 0 416c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-416-48 0 0 416c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-160-48 0C71.6 320 0 248.4 0 160S71.6 0 160 0z"/></svg>',paste:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M64 0C28.7 0 0 28.7 0 64L0 384c0 35.3 28.7 64 64 64l112 0 0-224c0-61.9 50.1-112 112-112l64 0 0-48c0-35.3-28.7-64-64-64L64 0zM248 112l-144 0c-13.3 0-24-10.7-24-24s10.7-24 24-24l144 0c13.3 0 24 10.7 24 24s-10.7 24-24 24zm40 48c-35.3 0-64 28.7-64 64l0 224c0 35.3 28.7 64 64 64l160 0c35.3 0 64-28.7 64-64l0-165.5c0-17-6.7-33.3-18.7-45.3l-58.5-58.5c-12-12-28.3-18.7-45.3-18.7L288 160z"/></svg>',pause:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M48 32C21.5 32 0 53.5 0 80L0 432c0 26.5 21.5 48 48 48l64 0c26.5 0 48-21.5 48-48l0-352c0-26.5-21.5-48-48-48L48 32zm224 0c-26.5 0-48 21.5-48 48l0 352c0 26.5 21.5 48 48 48l64 0c26.5 0 48-21.5 48-48l0-352c0-26.5-21.5-48-48-48l-64 0z"/></svg>',"picture-in-picture":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M448 32c35.3 0 64 28.7 64 64l0 112-64 0 0-112-384 0 0 320 144 0 0 64-144 0-6.5-.3c-30.1-3.1-54.1-27-57.1-57.1L0 416 0 96C0 62.9 25.2 35.6 57.5 32.3L64 32 448 32zm16 224c26.5 0 48 21.5 48 48l0 128c0 26.5-21.5 48-48 48l-160 0c-26.5 0-48-21.5-48-48l0-128c0-26.5 21.5-48 48-48l160 0z"/></svg>',play:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M91.2 36.9c-12.4-6.8-27.4-6.5-39.6 .7S32 57.9 32 72l0 368c0 14.1 7.5 27.2 19.6 34.4s27.2 7.5 39.6 .7l336-184c12.8-7 20.8-20.5 20.8-35.1s-8-28.1-20.8-35.1l-336-184z"/></svg>',"play-circle":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 256a256 256 0 1 1 512 0 256 256 0 1 1 -512 0zM188.3 147.1c-7.6 4.2-12.3 12.3-12.3 20.9l0 176c0 8.7 4.7 16.7 12.3 20.9s16.8 4.1 24.3-.5l144-88c7.1-4.4 11.5-12.1 11.5-20.5s-4.4-16.1-11.5-20.5l-144-88c-7.4-4.5-16.7-4.7-24.3-.5z"/></svg>',plus:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M352 128C352 110.3 337.7 96 320 96C302.3 96 288 110.3 288 128L288 288L128 288C110.3 288 96 302.3 96 320C96 337.7 110.3 352 128 352L288 352L288 512C288 529.7 302.3 544 320 544C337.7 544 352 529.7 352 512L352 352L512 352C529.7 352 544 337.7 544 320C544 302.3 529.7 288 512 288L352 288L352 128z"/></svg>',"quote-left":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 216C0 149.7 53.7 96 120 96l8 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-8 0c-30.9 0-56 25.1-56 56l0 8 64 0c35.3 0 64 28.7 64 64l0 64c0 35.3-28.7 64-64 64l-64 0c-35.3 0-64-28.7-64-64L0 216zm256 0c0-66.3 53.7-120 120-120l8 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-8 0c-30.9 0-56 25.1-56 56l0 8 64 0c35.3 0 64 28.7 64 64l0 64c0 35.3-28.7 64-64 64l-64 0c-35.3 0-64-28.7-64-64l0-136z"/></svg>',"rotate-left":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M24 192l144 0c9.7 0 18.5-5.8 22.2-14.8s1.7-19.3-5.2-26.2l-46.7-46.7c75.3-58.6 184.3-53.3 253.5 15.9 75 75 75 196.5 0 271.5s-196.5 75-271.5 0c-10.2-10.2-19-21.3-26.4-33-9.5-14.9-29.3-19.3-44.2-9.8s-19.3 29.3-9.8 44.2C49.7 408.7 61.4 423.5 75 437 175 537 337 537 437 437S537 175 437 75C342.8-19.3 193.3-24.7 92.7 58.8L41 7C34.1 .2 23.8-1.9 14.8 1.8S0 14.3 0 24L0 168c0 13.3 10.7 24 24 24z"/></svg>',"rotate-right":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M488 192l-144 0c-9.7 0-18.5-5.8-22.2-14.8s-1.7-19.3 5.2-26.2l46.7-46.7c-75.3-58.6-184.3-53.3-253.5 15.9-75 75-75 196.5 0 271.5s196.5 75 271.5 0c8.2-8.2 15.5-16.9 21.9-26.1 10.1-14.5 30.1-18 44.6-7.9s18 30.1 7.9 44.6c-8.5 12.2-18.2 23.8-29.1 34.7-100 100-262.1 100-362 0S-25 175 75 75c94.3-94.3 243.7-99.6 344.3-16.2L471 7c6.9-6.9 17.2-8.9 26.2-5.2S512 14.3 512 24l0 144c0 13.3-10.7 24-24 24z"/></svg>',star:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M309.5-18.9c-4.1-8-12.4-13.1-21.4-13.1s-17.3 5.1-21.4 13.1L193.1 125.3 33.2 150.7c-8.9 1.4-16.3 7.7-19.1 16.3s-.5 18 5.8 24.4l114.4 114.5-25.2 159.9c-1.4 8.9 2.3 17.9 9.6 23.2s16.9 6.1 25 2L288.1 417.6 432.4 491c8 4.1 17.7 3.3 25-2s11-14.2 9.6-23.2L441.7 305.9 556.1 191.4c6.4-6.4 8.6-15.8 5.8-24.4s-10.1-14.9-19.1-16.3L383 125.3 309.5-18.9z"/></svg>',strikethrough:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M96 157.5C96 88.2 152.2 32 221.5 32L368 32c17.7 0 32 14.3 32 32s-14.3 32-32 32L221.5 96c-34 0-61.5 27.5-61.5 61.5 0 31 23.1 57.2 53.9 61l44.1 5.5 222 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 288c-17.7 0-32-14.3-32-32s14.3-32 32-32l83.1 0C103 204.6 96 181.8 96 157.5zM349.2 336l65.5 0c.9 6.1 1.4 12.2 1.4 18.5 0 69.3-56.2 125.5-125.5 125.5L144 480c-17.7 0-32-14.3-32-32s14.3-32 32-32l146.5 0c34 0 61.5-27.5 61.5-61.5 0-6.4-1-12.7-2.8-18.5z"/></svg>',subscript:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M96 64C78.3 64 64 78.3 64 96s14.3 32 32 32l15.3 0 89.6 128-89.6 128-15.3 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l32 0c10.4 0 20.2-5.1 26.2-13.6L240 311.8 325.8 434.4c6 8.6 15.8 13.6 26.2 13.6l32 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-15.3 0-89.6-128 89.6-128 15.3 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-32 0c-10.4 0-20.2 5.1-26.2 13.6L240 200.2 154.2 77.6C148.2 69.1 138.4 64 128 64L96 64zM544 320c0-11.1-5.7-21.4-15.2-27.2s-21.2-6.4-31.1-1.4l-32 16c-15.8 7.9-22.2 27.1-14.3 42.9 5.6 11.2 16.9 17.7 28.6 17.7l0 80c-17.7 0-32 14.3-32 32s14.3 32 32 32l64 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l0-128z"/></svg>',superscript:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M544 32c0-11.1-5.7-21.4-15.2-27.2s-21.2-6.4-31.1-1.4l-32 16C449.9 27.3 443.5 46.5 451.4 62.3 457 73.5 468.3 80 480 80l0 80c-17.7 0-32 14.3-32 32s14.3 32 32 32l64 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l0-128zM96 64C78.3 64 64 78.3 64 96s14.3 32 32 32l15.3 0 89.6 128-89.6 128-15.3 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l32 0c10.4 0 20.2-5.1 26.2-13.6L240 311.8 325.8 434.4c6 8.6 15.8 13.6 26.2 13.6l32 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-15.3 0-89.6-128 89.6-128 15.3 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-32 0c-10.4 0-20.2 5.1-26.2 13.6L240 200.2 154.2 77.6C148.2 69.1 138.4 64 128 64L96 64z"/></svg>',table:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M384 32c35.3 0 64 28.7 64 64l0 320c0 35.3-28.7 64-64 64l-320 0-6.5-.3C25.2 476.4 0 449.1 0 416L0 96C0 60.7 28.7 32 64 32l320 0zM64 320l0 96 128 0 0-96-128 0zm192 0l0 96 128 0 0-96-128 0zM64 256l128 0 0-96-128 0 0 96zm192 0l128 0 0-96-128 0 0 96z"/></svg>',"table-cells":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M384 96l0 64-64 0 0-64 64 0zm0 128l0 64-64 0 0-64 64 0zm0 128l0 64-64 0 0-64 64 0zM256 288l-64 0 0-64 64 0 0 64zm-64 64l64 0 0 64-64 0 0-64zm-64-64l-64 0 0-64 64 0 0 64zM64 352l64 0 0 64-64 0 0-64zm0-192l0-64 64 0 0 64-64 0zm128 0l0-64 64 0 0 64-64 0zM64 32C28.7 32 0 60.7 0 96L0 416c0 35.3 28.7 64 64 64l320 0c35.3 0 64-28.7 64-64l0-320c0-35.3-28.7-64-64-64L64 32z"/></svg>',"table-cells-large":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M384 96l-128 0 0 128 128 0 0-128zm64 128l0 192c0 35.3-28.7 64-64 64L64 480c-35.3 0-64-28.7-64-64L0 96C0 60.7 28.7 32 64 32l320 0c35.3 0 64 28.7 64 64l0 128zM64 288l0 128 128 0 0-128-128 0zm128-64l0-128-128 0 0 128 128 0zm64 64l0 128 128 0 0-128-128 0z"/></svg>',"table-columns":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 96C0 60.7 28.7 32 64 32l320 0c35.3 0 64 28.7 64 64l0 320c0 35.3-28.7 64-64 64L64 480c-35.3 0-64-28.7-64-64L0 96zm64 64l0 256 128 0 0-256-128 0zm320 0l-128 0 0 256 128 0 0-256z"/></svg>',"text-slash":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M41-24.9c-9.4-9.4-24.6-9.4-33.9 0S-2.3-.3 7 9.1l528 528c9.4 9.4 24.6 9.4 33.9 0s9.4-24.6 0-33.9L322.7 256.9 368.2 96 471 96 465 120.2c-4.3 17.1 6.1 34.5 23.3 38.8s34.5-6.1 38.8-23.3l11-44.1C545.6 61.3 522.7 32 491.5 32l-319 0c-19.8 0-37.3 12.1-44.5 30.1l-87-87zM180.4 114.5l4.6-18.5 116.7 0-30.8 109-90.5-90.5zM241 310.8L211.3 416 160 416c-17.7 0-32 14.3-32 32s14.3 32 32 32l160 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-42.2 0 15.1-53.3-51.9-51.9z"/></svg>',thumbtack:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M32 32C32 14.3 46.3 0 64 0L320 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-29.5 0 10.3 134.1c37.1 21.2 65.8 56.4 78.2 99.7l3.8 13.4c2.8 9.7 .8 20-5.2 28.1S362 352 352 352L32 352c-10 0-19.5-4.7-25.5-12.7s-8-18.4-5.2-28.1L5 297.8c12.4-43.3 41-78.5 78.2-99.7L93.5 64 64 64C46.3 64 32 49.7 32 32zM160 400l64 0 0 112c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-112z"/></svg>',trash:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M136.7 5.9L128 32 32 32C14.3 32 0 46.3 0 64S14.3 96 32 96l384 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-96 0-8.7-26.1C306.9-7.2 294.7-16 280.9-16L167.1-16c-13.8 0-26 8.8-30.4 21.9zM416 144L32 144 53.1 467.1C54.7 492.4 75.7 512 101 512L347 512c25.3 0 46.3-19.6 47.9-44.9L416 144z"/></svg>',underline:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M0 32C0 14.3 14.3 0 32 0L96 0c17.7 0 32 14.3 32 32S113.7 64 96 64l0 160c0 53 43 96 96 96s96-43 96-96l0-160c-17.7 0-32-14.3-32-32S270.3 0 288 0l64 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l0 160c0 88.4-71.6 160-160 160S32 312.4 32 224L32 64C14.3 64 0 49.7 0 32zM0 480c0-17.7 14.3-32 32-32l320 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 512c-17.7 0-32-14.3-32-32z"/></svg>',"up-down":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M406.6 502.6l96-96c9.2-9.2 11.9-22.9 6.9-34.9S492.9 352 480 352l-64 0 0-320c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 320-64 0c-12.9 0-24.6 7.8-29.6 19.8s-2.2 25.7 6.9 34.9l96 96c12.5 12.5 32.8 12.5 45.3 0zM150.6 9.4c-12.5-12.5-32.8-12.5-45.3 0l-96 96c-9.2 9.2-11.9 22.9-6.9 34.9S19.1 160 32 160l64 0 0 320c0 17.7 14.3 32 32 32s32-14.3 32-32l0-320 64 0c12.9 0 24.6-7.8 29.6-19.8s2.2-25.7-6.9-34.9l-96-96z"/></svg>',upload:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free 7.1.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M352 173.3L352 384C352 401.7 337.7 416 320 416C302.3 416 288 401.7 288 384L288 173.3L246.6 214.7C234.1 227.2 213.8 227.2 201.3 214.7C188.8 202.2 188.8 181.9 201.3 169.4L297.3 73.4C309.8 60.9 330.1 60.9 342.6 73.4L438.6 169.4C451.1 181.9 451.1 202.2 438.6 214.7C426.1 227.2 405.8 227.2 393.3 214.7L352 173.3zM320 464C364.2 464 400 428.2 400 384L480 384C515.3 384 544 412.7 544 448L544 480C544 515.3 515.3 544 480 544L160 544C124.7 544 96 515.3 96 480L96 448C96 412.7 124.7 384 160 384L240 384C240 428.2 275.8 464 320 464zM464 488C477.3 488 488 477.3 488 464C488 450.7 477.3 440 464 440C450.7 440 440 450.7 440 464C440 477.3 450.7 488 464 488z"/></svg>',user:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M224 248a120 120 0 1 0 0-240 120 120 0 1 0 0 240zm-29.7 56C95.8 304 16 383.8 16 482.3 16 498.7 29.3 512 45.7 512l356.6 0c16.4 0 29.7-13.3 29.7-29.7 0-98.5-79.8-178.3-178.3-178.3l-59.4 0z"/></svg>',volume:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M48 352l48 0 134.1 119.2c6.4 5.7 14.6 8.8 23.1 8.8 19.2 0 34.8-15.6 34.8-34.8l0-378.4c0-19.2-15.6-34.8-34.8-34.8-8.5 0-16.7 3.1-23.1 8.8L96 160 48 160c-26.5 0-48 21.5-48 48l0 96c0 26.5 21.5 48 48 48zM441.1 107c-10.3-8.4-25.4-6.8-33.8 3.5s-6.8 25.4 3.5 33.8C443.3 170.7 464 210.9 464 256s-20.7 85.3-53.2 111.8c-10.3 8.4-11.8 23.5-3.5 33.8s23.5 11.8 33.8 3.5c43.2-35.2 70.9-88.9 70.9-149s-27.7-113.8-70.9-149zm-60.5 74.5c-10.3-8.4-25.4-6.8-33.8 3.5s-6.8 25.4 3.5 33.8C361.1 227.6 368 241 368 256s-6.9 28.4-17.7 37.3c-10.3 8.4-11.8 23.5-3.5 33.8s23.5 11.8 33.8 3.5C402.1 312.9 416 286.1 416 256s-13.9-56.9-35.5-74.5z"/></svg>',"volume-low":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M48 352l48 0 134.1 119.2c6.4 5.7 14.6 8.8 23.1 8.8 19.2 0 34.8-15.6 34.8-34.8l0-378.4c0-19.2-15.6-34.8-34.8-34.8-8.5 0-16.7 3.1-23.1 8.8L96 160 48 160c-26.5 0-48 21.5-48 48l0 96c0 26.5 21.5 48 48 48zM380.6 181.5c-10.3-8.4-25.4-6.8-33.8 3.5s-6.8 25.4 3.5 33.8C361.1 227.6 368 241 368 256s-6.9 28.4-17.7 37.3c-10.3 8.4-11.8 23.5-3.5 33.8s23.5 11.8 33.8 3.5C402.1 312.9 416 286.1 416 256s-13.9-56.9-35.5-74.5z"/></svg>',"volume-xmark":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M48 352l48 0 134.1 119.2c6.4 5.7 14.6 8.8 23.1 8.8 19.2 0 34.8-15.6 34.8-34.8l0-378.4c0-19.2-15.6-34.8-34.8-34.8-8.5 0-16.7 3.1-23.1 8.8L96 160 48 160c-26.5 0-48 21.5-48 48l0 96c0 26.5 21.5 48 48 48zM367 175c-9.4 9.4-9.4 24.6 0 33.9l47 47-47 47c-9.4 9.4-9.4 24.6 0 33.9s24.6 9.4 33.9 0l47-47 47 47c9.4 9.4 24.6 9.4 33.9 0s9.4-24.6 0-33.9l-47-47 47-47c9.4-9.4 9.4-24.6 0-33.9s-24.6-9.4-33.9 0l-47 47-47-47c-9.4-9.4-24.6-9.4-33.9 0z"/></svg>',xmark:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 384 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M55.1 73.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L147.2 256 9.9 393.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0L192.5 301.3 329.9 438.6c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L237.8 256 375.1 118.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L192.5 210.7 55.1 73.4z"/></svg>'},regular:{calendar:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M216 64C229.3 64 240 74.7 240 88L240 128L400 128L400 88C400 74.7 410.7 64 424 64C437.3 64 448 74.7 448 88L448 128L480 128C515.3 128 544 156.7 544 192L544 480C544 515.3 515.3 544 480 544L160 544C124.7 544 96 515.3 96 480L96 192C96 156.7 124.7 128 160 128L192 128L192 88C192 74.7 202.7 64 216 64zM216 176L160 176C151.2 176 144 183.2 144 192L144 240L496 240L496 192C496 183.2 488.8 176 480 176L216 176zM144 288L144 480C144 488.8 151.2 496 160 496L480 496C488.8 496 496 488.8 496 480L496 288L144 288z"/></svg>',"circle-question":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M464 256a208 208 0 1 0 -416 0 208 208 0 1 0 416 0zM0 256a256 256 0 1 1 512 0 256 256 0 1 1 -512 0zm256-80c-17.7 0-32 14.3-32 32 0 13.3-10.7 24-24 24s-24-10.7-24-24c0-44.2 35.8-80 80-80s80 35.8 80 80c0 47.2-36 67.2-56 74.5l0 3.8c0 13.3-10.7 24-24 24s-24-10.7-24-24l0-8.1c0-20.5 14.8-35.2 30.1-40.2 6.4-2.1 13.2-5.5 18.2-10.3 4.3-4.2 7.7-10 7.7-19.6 0-17.7-14.3-32-32-32zM224 368a32 32 0 1 1 64 0 32 32 0 1 1 -64 0z"/></svg>',"circle-xmark":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M256 48a208 208 0 1 1 0 416 208 208 0 1 1 0-416zm0 464a256 256 0 1 0 0-512 256 256 0 1 0 0 512zM167 167c-9.4 9.4-9.4 24.6 0 33.9l55 55-55 55c-9.4 9.4-9.4 24.6 0 33.9s24.6 9.4 33.9 0l55-55 55 55c9.4 9.4 24.6 9.4 33.9 0s9.4-24.6 0-33.9l-55-55 55-55c9.4-9.4 9.4-24.6 0-33.9s-24.6-9.4-33.9 0l-55 55-55-55c-9.4-9.4-24.6-9.4-33.9 0z"/></svg>',clock:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640"><!--!Font Awesome Free v7.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2026 Fonticons, Inc.--><path d="M528 320C528 434.9 434.9 528 320 528C205.1 528 112 434.9 112 320C112 205.1 205.1 112 320 112C434.9 112 528 205.1 528 320zM64 320C64 461.4 178.6 576 320 576C461.4 576 576 461.4 576 320C576 178.6 461.4 64 320 64C178.6 64 64 178.6 64 320zM296 184L296 320C296 328 300 335.5 306.7 340L402.7 404C413.7 411.4 428.6 408.4 436 397.3C443.4 386.2 440.4 371.4 429.3 364L344 307.2L344 184C344 170.7 333.3 160 320 160C306.7 160 296 170.7 296 184z"/></svg>',copy:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M384 336l-192 0c-8.8 0-16-7.2-16-16l0-256c0-8.8 7.2-16 16-16l133.5 0c4.2 0 8.3 1.7 11.3 4.7l58.5 58.5c3 3 4.7 7.1 4.7 11.3L400 320c0 8.8-7.2 16-16 16zM192 384l192 0c35.3 0 64-28.7 64-64l0-197.5c0-17-6.7-33.3-18.7-45.3L370.7 18.7C358.7 6.7 342.5 0 325.5 0L192 0c-35.3 0-64 28.7-64 64l0 256c0 35.3 28.7 64 64 64zM64 128c-35.3 0-64 28.7-64 64L0 448c0 35.3 28.7 64 64 64l192 0c35.3 0 64-28.7 64-64l0-16-48 0 0 16c0 8.8-7.2 16-16 16L64 464c-8.8 0-16-7.2-16-16l0-256c0-8.8 7.2-16 16-16l16 0 0-48-16 0z"/></svg>',eye:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M288 80C222.8 80 169.2 109.6 128.1 147.7 89.6 183.5 63 226 49.4 256 63 286 89.6 328.5 128.1 364.3 169.2 402.4 222.8 432 288 432s118.8-29.6 159.9-67.7C486.4 328.5 513 286 526.6 256 513 226 486.4 183.5 447.9 147.7 406.8 109.6 353.2 80 288 80zM95.4 112.6C142.5 68.8 207.2 32 288 32s145.5 36.8 192.6 80.6c46.8 43.5 78.1 95.4 93 131.1 3.3 7.9 3.3 16.7 0 24.6-14.9 35.7-46.2 87.7-93 131.1-47.1 43.7-111.8 80.6-192.6 80.6S142.5 443.2 95.4 399.4c-46.8-43.5-78.1-95.4-93-131.1-3.3-7.9-3.3-16.7 0-24.6 14.9-35.7 46.2-87.7 93-131.1zM288 336c44.2 0 80-35.8 80-80 0-29.6-16.1-55.5-40-69.3-1.4 59.7-49.6 107.9-109.3 109.3 13.8 23.9 39.7 40 69.3 40zm-79.6-88.4c2.5 .3 5 .4 7.6 .4 35.3 0 64-28.7 64-64 0-2.6-.2-5.1-.4-7.6-37.4 3.9-67.2 33.7-71.1 71.1zm45.6-115c10.8-3 22.2-4.5 33.9-4.5 8.8 0 17.5 .9 25.8 2.6 .3 .1 .5 .1 .8 .2 57.9 12.2 101.4 63.7 101.4 125.2 0 70.7-57.3 128-128 128-61.6 0-113-43.5-125.2-101.4-1.8-8.6-2.8-17.5-2.8-26.6 0-11 1.4-21.8 4-32 .2-.7 .3-1.3 .5-1.9 11.9-43.4 46.1-77.6 89.5-89.5z"/></svg>',"eye-slash":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M41-24.9c-9.4-9.4-24.6-9.4-33.9 0S-2.3-.3 7 9.1l528 528c9.4 9.4 24.6 9.4 33.9 0s9.4-24.6 0-33.9l-96.4-96.4c2.7-2.4 5.4-4.8 8-7.2 46.8-43.5 78.1-95.4 93-131.1 3.3-7.9 3.3-16.7 0-24.6-14.9-35.7-46.2-87.7-93-131.1-47.1-43.7-111.8-80.6-192.6-80.6-56.8 0-105.6 18.2-146 44.2L41-24.9zM176.9 111.1c32.1-18.9 69.2-31.1 111.1-31.1 65.2 0 118.8 29.6 159.9 67.7 38.5 35.7 65.1 78.3 78.6 108.3-13.6 30-40.2 72.5-78.6 108.3-3.1 2.8-6.2 5.6-9.4 8.4L393.8 328c14-20.5 22.2-45.3 22.2-72 0-70.7-57.3-128-128-128-26.7 0-51.5 8.2-72 22.2l-39.1-39.1zm182 182l-108-108c11.1-5.8 23.7-9.1 37.1-9.1 44.2 0 80 35.8 80 80 0 13.4-3.3 26-9.1 37.1zM103.4 173.2l-34-34c-32.6 36.8-55 75.8-66.9 104.5-3.3 7.9-3.3 16.7 0 24.6 14.9 35.7 46.2 87.7 93 131.1 47.1 43.7 111.8 80.6 192.6 80.6 37.3 0 71.2-7.9 101.5-20.6L352.2 422c-20 6.4-41.4 10-64.2 10-65.2 0-118.8-29.6-159.9-67.7-38.5-35.7-65.1-78.3-78.6-108.3 10.4-23.1 28.6-53.6 54-82.8z"/></svg>',star:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512"><!--! Font Awesome Free 7.0.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free Copyright 2025 Fonticons, Inc. --><path d="M288.1-32c9 0 17.3 5.1 21.4 13.1L383 125.3 542.9 150.7c8.9 1.4 16.3 7.7 19.1 16.3s.5 18-5.8 24.4L441.7 305.9 467 465.8c1.4 8.9-2.3 17.9-9.6 23.2s-17 6.1-25 2L288.1 417.6 143.8 491c-8 4.1-17.7 3.3-25-2s-11-14.2-9.6-23.2L134.4 305.9 20 191.4c-6.4-6.4-8.6-15.8-5.8-24.4s10.1-14.9 19.1-16.3l159.9-25.4 73.6-144.2c4.1-8 12.4-13.1 21.4-13.1zm0 76.8L230.3 158c-3.5 6.8-10 11.6-17.6 12.8l-125.5 20 89.8 89.9c5.4 5.4 7.9 13.1 6.7 20.7l-19.8 125.5 113.3-57.6c6.8-3.5 14.9-3.5 21.8 0l113.3 57.6-19.8-125.5c-1.2-7.6 1.3-15.3 6.7-20.7l89.8-89.9-125.5-20c-7.6-1.2-14.1-6-17.6-12.8L288.1 44.8z"/></svg>'}},Wc=new Map,om={name:"system",resolver:(t,e="classic",i="solid")=>{let o=a=>{let l=a?.[i]?.[t]??(wr[i]??wr.solid)[t]??wr.regular[t]??wr.regular["circle-question"];return l?im(l):""},n=Xs(t,Hi(),gn()),r=Hc[n];if(!r)return o();let s=Wc.get(n);return s||(s=r().then(a=>a.default,()=>{}),Wc.set(n,s)),s.then(o)},mutator:t=>{t.hasAttribute("fill")||t.setAttribute("fill","currentColor")}},Vc=om});function Zs(t){Ks.add(t)}function Gs(t){Ks.delete(t)}function bn(t){return vr.find(e=>e.name===t)}function Qs(t,e){jc(t),vr.push({name:t,resolver:e.resolver,mutator:e.mutator,spriteSheet:e.spriteSheet}),Ks.forEach(i=>{i.library===t&&i.setIcon()})}function jc(t){vr=vr.filter(e=>e.name!==t)}var vr,Ks,je=y(()=>{Ve();ze();ce();vr=[Uc,Vc],Ks=new Set});var Yc,ni=y(()=>{Yc=class extends Event{constructor(){super("wa-error",{bubbles:!0,cancelable:!1,composed:!0})}}});var Xc,ri=y(()=>{Xc=class extends Event{constructor(){super("wa-load",{bubbles:!0,cancelable:!1,composed:!0})}}});var J3,Kc,Zc,nm,Gc,Js=y(()=>{ti();({I:J3}=ec),Kc=(t,e)=>e===void 0?t?._$litType$!==void 0:t?._$litType$===e,Zc=t=>t.strings===void 0,nm={},Gc=(t,e=nm)=>t._$AH=e});var Qc=y(()=>{Js()});var wn,yr,ta,ea,Kt,fi=y(()=>{oi();It();je();ce();ni();ri();yt();ut();K();qt();Qc();wn=Symbol(),yr=Symbol(),ea=new Map,Kt=class extends ht{constructor(){super(...arguments),this.svg=null,this.autoWidth=!1,this.swapOpacity=!1,this.label="",this.library="default",this.rotate=0,this.resolveIcon=async(t,e)=>{let i;if(e?.spriteSheet){this.hasUpdated||await this.updateComplete,this.svg=P`<svg part="svg">
        <use part="use" href="${t}"></use>
      </svg>`,await this.updateComplete;let o=this.shadowRoot.querySelector("[part='svg']");return typeof e.mutator=="function"&&e.mutator(o,this),this.svg}try{if(i=await fetch(t,{mode:"cors"}),!i.ok)return i.status===410?wn:yr}catch{return yr}try{let o=document.createElement("div");o.innerHTML=await i.text();let n=o.firstElementChild;if(n?.tagName?.toLowerCase()!=="svg")return wn;ta||(ta=new DOMParser);let s=ta.parseFromString(n.outerHTML,"text/html").body.querySelector("svg");return s?(s.part.add("svg"),document.adoptNode(s)):wn}catch{return wn}}}connectedCallback(){super.connectedCallback(),Zs(this)}firstUpdated(t){super.firstUpdated(t),this.hasAttribute("rotate")&&this.style.setProperty("--rotate-angle",`${this.rotate}deg`),this.setIcon()}disconnectedCallback(){super.disconnectedCallback(),Gs(this)}async getIconSource(){let t=bn(this.library),e=this.family||Hi();if(this.name&&t){let i=this.canvas==="auto"||this.autoWidth,o;try{o=await t.resolver(this.name,e,this.variant,i)}catch{o=void 0}return{url:o,fromLibrary:!0}}return{url:this.src,fromLibrary:!1}}handleLabelChange(){typeof this.label=="string"&&this.label.length>0?(this.setAttribute("role","img"),this.setAttribute("aria-label",this.label),this.removeAttribute("aria-hidden")):(this.removeAttribute("role"),this.removeAttribute("aria-label"),this.setAttribute("aria-hidden","true"))}async setIcon(){let{url:t,fromLibrary:e}=await this.getIconSource(),i=e?bn(this.library):void 0;if(!t){this.svg=null;return}let o=ea.get(t);o||(o=this.resolveIcon(t,i),ea.set(t,o));let n=await o;n===yr&&ea.delete(t);let r=await this.getIconSource();if(t===r.url){if(Kc(n)){this.svg=n;return}switch(n){case yr:case wn:this.svg=null,this.dispatchEvent(new Yc);break;default:this.svg=n.cloneNode(!0),i?.mutator?.(this.svg,this),this.dispatchEvent(new Xc)}}}willUpdate(t){return this.style||this.setStyleProperty("--rotate-angle",`${this.rotate}deg`),super.willUpdate(t)}updated(t){super.updated(t);let e=bn(this.library);this.hasAttribute("rotate")&&this.style.setProperty("--rotate-angle",`${this.rotate}deg`);let i=this.shadowRoot?.querySelector("svg");i&&e?.mutator?.(i,this)}render(){return this.hasUpdated?this.svg:P`<svg part="svg" width="16" height="16" viewBox="0 0 16 16"></svg>`}};Kt.css=Fc;u([Et()],Kt.prototype,"svg",2);u([f({reflect:!0})],Kt.prototype,"name",2);u([f({reflect:!0})],Kt.prototype,"family",2);u([f({reflect:!0})],Kt.prototype,"variant",2);u([f({reflect:!0})],Kt.prototype,"canvas",2);u([f({attribute:"auto-width",type:Boolean,reflect:!0})],Kt.prototype,"autoWidth",2);u([f({attribute:"swap-opacity",type:Boolean,reflect:!0})],Kt.prototype,"swapOpacity",2);u([f()],Kt.prototype,"src",2);u([f()],Kt.prototype,"label",2);u([f({reflect:!0})],Kt.prototype,"library",2);u([f({type:Number,reflect:!0})],Kt.prototype,"rotate",2);u([f({type:String,reflect:!0})],Kt.prototype,"flip",2);u([f({type:String,reflect:!0})],Kt.prototype,"animation",2);u([st("label")],Kt.prototype,"handleLabelChange",1);u([st(["family","name","library","variant","src","autoWidth","canvas","swapOpacity"],{waitUntilFirstUpdate:!0})],Kt.prototype,"setIcon",1);Kt=u([at("wa-icon")],Kt)});var Jc=y(()=>{Tc();Is();ao();pn();Ms();ge();be();we();ve();ei();Us();Ws();br();Fo();uo();Bo();le();xe();Te();Ui();fr();Jt();fi();oi();It();Mt();ii();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var th,ia=y(()=>{th=class extends Event{constructor(t){super("wa-select",{bubbles:!0,cancelable:!0,composed:!0}),this.detail=t}}});function*vn(t=document.activeElement){t!=null&&(yield t,"shadowRoot"in t&&t.shadowRoot&&t.shadowRoot.mode!=="closed"&&(yield*vn(t.shadowRoot.activeElement)))}var oa=y(()=>{});var eh,na=y(()=>{K();eh=Y`
  :host {
    --show-duration: var(--wa-transition-fast);
    --hide-duration: var(--wa-transition-fast);
    display: contents;
  }

  /* Pass through from dropdown to the popup */
  wa-popup {
    --show-duration: inherit;
    --hide-duration: inherit;
  }

  #menu {
    display: flex;
    flex-direction: column;
    width: max-content;
    margin: 0;
    padding: 0.25em;
    border: var(--wa-border-style) var(--wa-border-width-s) var(--wa-color-surface-border);
    border-radius: var(--wa-border-radius-m);
    background-color: var(--wa-color-surface-raised);
    box-shadow: var(--wa-shadow-m);
    color: var(--wa-color-text-normal);
    text-align: start;
    user-select: none;
    overflow: auto;
    overscroll-behavior: none;
    max-width: var(--auto-size-available-width) !important;
    max-height: var(--auto-size-available-height) !important;

    &.show {
      animation: show var(--show-duration) ease;
    }

    &.hide {
      animation: show var(--hide-duration) ease reverse;
    }

    ::slotted(h1),
    ::slotted(h2),
    ::slotted(h3),
    ::slotted(h4),
    ::slotted(h5),
    ::slotted(h6) {
      display: block !important;
      margin: 0.25em 0 !important;
      padding: 0.25em 0.75em !important;
      color: var(--wa-color-text-quiet);
      font-family: var(--wa-font-family-body) !important;
      font-weight: var(--wa-font-weight-semibold) !important;
      font-size: var(--wa-font-size-smaller) !important;
    }

    ::slotted(wa-divider) {
      --spacing: 0.25em; /* Component-specific, left as-is */
    }
  }

  wa-popup[data-current-placement^='top'] #menu {
    transform-origin: bottom;
  }

  wa-popup[data-current-placement^='bottom'] #menu {
    transform-origin: top;
  }

  wa-popup[data-current-placement^='left'] #menu {
    transform-origin: right;
  }

  wa-popup[data-current-placement^='right'] #menu {
    transform-origin: left;
  }

  wa-popup[data-current-placement='left-start'] #menu {
    transform-origin: right top;
  }

  wa-popup[data-current-placement='left-end'] #menu {
    transform-origin: right bottom;
  }

  wa-popup[data-current-placement='right-start'] #menu {
    transform-origin: left top;
  }

  wa-popup[data-current-placement='right-end'] #menu {
    transform-origin: left bottom;
  }

  @keyframes show {
    from {
      scale: 0.9;
      opacity: 0;
    }
    to {
      scale: 1;
      opacity: 1;
    }
  }
`});var ih,oh=y(()=>{ih="useandom-26T198340PX75pxJACKVERYMINDBUSHWOLF_GQZbfghjklqvwyzrict"});var nh,rh=y(()=>{oh();nh=(t=21)=>{let e="",i=crypto.getRandomValues(new Uint8Array(t|=0));for(;t--;)e+=ih[i[t]&63];return e}});function si(t,e,i){let o=n=>Object.is(n,-0)?0:n;return t<e?o(e):t>i?o(i):o(t)}function qo(t=""){return`${t}${nh()}`}var Li=y(()=>{rh();});function Cn(t,e,i){return gi(t,Ai(e,i))}function po(t,e){return typeof t=="function"?t(e):t}function mo(t){return t.split("-")[0]}function fo(t){return t.split("-")[1]}function ra(t){return t==="x"?"y":"x"}function Sn(t){return t==="y"?"height":"width"}function ai(t){let e=t[0];return e==="t"||e==="b"?"y":"x"}function kr(t){return ra(ai(t))}function sh(t,e,i){i===void 0&&(i=!1);let o=fo(t),n=kr(t),r=Sn(n),s=n==="x"?o===(i?"end":"start")?"right":"left":o==="start"?"bottom":"top";return e.reference[r]>e.floating[r]&&(s=yn(s)),[s,yn(s)]}function ah(t){let e=yn(t);return[xr(t),e,xr(e)]}function xr(t){return t.includes("start")?t.replace("start","end"):t.replace("end","start")}function sm(t,e,i){return ai(t)==="y"?e!==!!i?["left","right"]:["right","left"]:e?["top","bottom"]:["bottom","top"]}function lh(t,e,i,o){let n=fo(t),r=sm(t,i==="start",o);return n&&(r=r.map(s=>s+"-"+n),e&&(r=r.concat(r.map(xr)))),r}function yn(t){let e=mo(t);return rm[e]+t.slice(e.length)}function am(t){var e,i,o,n;return{top:(e=t.top)!=null?e:0,right:(i=t.right)!=null?i:0,bottom:(o=t.bottom)!=null?o:0,left:(n=t.left)!=null?n:0}}function sa(t){return typeof t!="number"?am(t):{top:t,right:t,bottom:t,left:t}}function go(t){let{x:e,y:i,width:o,height:n}=t;return{width:o,height:n,top:i,left:e,right:e+o,bottom:i+n,x:e,y:i}}var Ai,gi,xn,kn,Ei,rm,Cr=y(()=>{Ai=Math.min,gi=Math.max,xn=Math.round,kn=Math.floor,Ei=t=>({x:t,y:t}),rm={left:"right",right:"left",bottom:"top",top:"bottom"}});function ch(t,e,i){let{reference:o,floating:n}=t,r=ai(e),s=kr(e),a=Sn(r),l=Sn(s),h=mo(e),d=fo(e),p=o[l]/2-n[l]/2;return{[r]:h==="top"||h==="left"?o[r]-n[a]:o[r]+o[a],[s]:o[s]+o[l]/2-n[l]/2+(d?p*(d==="end"?1:-1)*(i&&r==="y"?-1:1):0)}}async function hh(t,e){var i;e===void 0&&(e={});let{x:o,y:n,platform:r,rects:s,elements:a,strategy:l}=t,{boundary:h="clippingAncestors",rootBoundary:d="viewport",elementContext:p="floating",altBoundary:b=!1,padding:w=0}=po(e,t),v=sa(w),m=a[b?p==="floating"?"reference":"floating":p],C=go(await r.getClippingRect({element:(i=await(r.isElement==null?void 0:r.isElement(m)))==null||i?m:m.contextElement||await(r.getDocumentElement==null?void 0:r.getDocumentElement(a.floating)),boundary:h,rootBoundary:d,strategy:l})),T=p==="floating"?{x:o,y:n,width:s.floating.width,height:s.floating.height}:s.reference,E=await(r.getOffsetParent==null?void 0:r.getOffsetParent(a.floating)),$=go(r.convertOffsetParentRelativeRectToViewportRelativeRect?await r.convertOffsetParentRelativeRectToViewportRelativeRect({elements:a,rect:T,offsetParent:E,strategy:l}):T),S=T.width?$.width/T.width:0,k=T.height?$.height/T.height:0,z=await(r.isElement==null?void 0:r.isElement(E))&&await(r.getScale==null?void 0:r.getScale(E))||{x:S||k||1,y:k||S||1};return{top:(C.top-$.top+v.top)/z.y,bottom:($.bottom-C.bottom+v.bottom)/z.y,left:(C.left-$.left+v.left)/z.x,right:($.right-C.right+v.right)/z.x}}async function hm(t,e){let{placement:i,platform:o,elements:n}=t,r=await(o.isRTL==null?void 0:o.isRTL(n.floating)),s=mo(i),a=fo(i),l=ai(i)==="y",h=cm.has(s)?-1:1,d=r&&l?-1:1,p=po(e,t),b,w=0,v;return typeof p=="number"?b=p:(b=p.mainAxis||0,w=p.crossAxis||0,v=p.alignmentAxis),a&&typeof v=="number"&&(w=a==="end"?v*-1:v),l?{x:w*d,y:b*h}:{x:b*h,y:w*d}}var lm,dh,uh,ph,cm,mh,fh,gh,bh=y(()=>{Cr();Cr();lm=50,dh=async(t,e,i)=>{let{placement:o="bottom",strategy:n="absolute",middleware:r=[],platform:s}=i,a=s.detectOverflow?s:{...s,detectOverflow:hh},l=await(s.isRTL==null?void 0:s.isRTL(e)),h=await s.getElementRects({reference:t,floating:e,strategy:n}),{x:d,y:p}=ch(h,o,l),b=o,w=0,v={};for(let _=0;_<r.length;_++){let m=r[_];if(!m)continue;let{name:C,fn:T}=m,{x:E,y:$,data:S,reset:k}=await T({x:d,y:p,initialPlacement:o,placement:b,strategy:n,middlewareData:v,rects:h,platform:a,elements:{reference:t,floating:e}});d=E??d,p=$??p,v[C]={...v[C],...S},k&&w<lm&&(w++,typeof k=="object"&&(k.placement&&(b=k.placement),k.rects&&(h=k.rects===!0?await s.getElementRects({reference:t,floating:e,strategy:n}):k.rects),{x:d,y:p}=ch(h,b,l)),_=-1)}return{x:d,y:p,placement:b,strategy:n,middlewareData:v}},uh=t=>({name:"arrow",options:t,async fn(e){let{placement:i,rects:o,platform:n,elements:r,middlewareData:s}=e,{element:a,padding:l=0}=po(t,e)||{};if(a==null)return{};let h=sa(l),d=kr(i),p=Sn(d),b=await n.getDimensions(a),w=d==="y",v=w?"top":"left",_=w?"bottom":"right",m=w?"clientHeight":"clientWidth",C=o.reference[p]+o.reference[d]-e[d]-o.floating[p],T=e[d]-o.reference[d],E=await(n.getOffsetParent==null?void 0:n.getOffsetParent(a)),$=E?E[m]:0;(!$||!await(n.isElement==null?void 0:n.isElement(E)))&&($=r.floating[m]||o.floating[p]);let S=C/2-T/2,k=$/2-b[p]/2-1,z=Ai(h[v],k),M=Ai(h[_],k),I=$-b[p]-M,R=$/2-b[p]/2+S,N=Cn(z,R,I),G=!s.arrow&&fo(i)!=null&&R!==N&&o.reference[p]/2-(R<z?z:M)-b[p]/2<0,W=G?R<z?R-z:R-I:0;return{[d]:e[d]+W,data:{[d]:N,centerOffset:R-N-W,...G&&{alignmentOffset:W}},reset:G}}}),ph=function(t){return t===void 0&&(t={}),{name:"flip",options:t,async fn(e){var i,o;let{placement:n,middlewareData:r,rects:s,initialPlacement:a,platform:l,elements:h}=e,{mainAxis:d=!0,crossAxis:p=!0,fallbackPlacements:b,fallbackStrategy:w="bestFit",fallbackAxisSideDirection:v="none",flipAlignment:_=!0,...m}=po(t,e);if((i=r.arrow)!=null&&i.alignmentOffset)return{};let C=mo(n),T=ai(a),E=mo(a)===a,$=await(l.isRTL==null?void 0:l.isRTL(h.floating)),S=b||(E||!_?[yn(a)]:ah(a)),k=v!=="none";!b&&k&&S.push(...lh(a,_,v,$));let z=[a,...S],M=await l.detectOverflow(e,m),I=[],R=((o=r.flip)==null?void 0:o.overflows)||[];if(d&&I.push(M[C]),p){let F=sh(n,s,$);I.push(M[F[0]],M[F[1]])}if(R=[...R,{placement:n,overflows:I}],!I.every(F=>F<=0)){var N,G;let F=(((N=r.flip)==null?void 0:N.index)||0)+1,ot=z[F];if(ot&&(!(p==="alignment"?T!==ai(ot):!1)||R.every(J=>ai(J.placement)===T?J.overflows[0]>0:!0)))return{data:{index:F,overflows:R},reset:{placement:ot}};let mt=(G=R.filter(H=>H.overflows[0]<=0).sort((H,J)=>H.overflows[1]-J.overflows[1])[0])==null?void 0:G.placement;if(!mt)if(w==="bestFit"){var W;mt=(W=R.filter(H=>{let J=ai(H.placement);return!k||J===T||J==="y"}).map(H=>[H.placement,H.overflows.reduce((J,B)=>J+(B>0?B:0),0)]).sort((H,J)=>H[1]-J[1])[0])==null?void 0:W[0]}else w==="initialPlacement"&&(mt=a);if(n!==mt)return{reset:{placement:mt}}}return{}}}},cm=new Set(["left","top"]);mh=function(t){return t===void 0&&(t=0),{name:"offset",options:t,async fn(e){var i,o;let{x:n,y:r,placement:s,middlewareData:a}=e,l=await hm(e,t);return s===((i=a.offset)==null?void 0:i.placement)&&(o=a.arrow)!=null&&o.alignmentOffset?{}:{x:n+l.x,y:r+l.y,data:{...l,placement:s}}}}},fh=function(t){return t===void 0&&(t={}),{name:"shift",options:t,async fn(e){let{x:i,y:o,placement:n,platform:r}=e,{mainAxis:s=!0,crossAxis:a=!1,limiter:l={fn:C=>{let{x:T,y:E}=C;return{x:T,y:E}}},...h}=po(t,e),d=await r.detectOverflow(e,h),p=ai(n),b=ra(p),w=e[b],v=e[p],_=(C,T)=>Cn(T+d[C==="y"?"top":"left"],T,T-d[C==="y"?"bottom":"right"]);s&&(w=_(b,w)),a&&(v=_(p,v));let m=l.fn({...e,[b]:w,[p]:v});return{...m,data:{x:m.x-i,y:m.y-o,enabled:{[b]:s,[p]:a}}}}}},gh=function(t){return t===void 0&&(t={}),{name:"size",options:t,async fn(e){let{placement:i,rects:o,platform:n,elements:r}=e,{apply:s=()=>{},...a}=po(t,e),l=await n.detectOverflow(e,a),h=mo(i),d=fo(i),p=ai(i)==="y",{width:b,height:w}=o.floating,v,_;p?(v=h,_=d===(await(n.isRTL==null?void 0:n.isRTL(r.floating))?"start":"end")?"left":"right"):(_=h,v=d==="end"?"top":"bottom");let m=w-l.top-l.bottom,C=b-l.left-l.right,T=Ai(w-l[v],m),E=Ai(b-l[_],C),$=e.middlewareData.shift,S=!$,k=T,z=E;$!=null&&$.enabled.x&&(z=C),$!=null&&$.enabled.y&&(k=m),S&&!d&&(p?z=b-2*gi(l.left,l.right):k=w-2*gi(l.top,l.bottom)),await s({...e,availableWidth:z,availableHeight:k});let M=await n.getDimensions(r.floating);return b!==M.width||w!==M.height?{reset:{rects:!0}}:{}}}}});function Sr(){return typeof window<"u"}function Uo(t){return vh(t)?(t.nodeName||"").toLowerCase():"#document"}function he(t){var e;return(t==null||(e=t.ownerDocument)==null?void 0:e.defaultView)||window}function li(t){var e;return(e=(vh(t)?t.ownerDocument:t.document)||window.document)==null?void 0:e.documentElement}function vh(t){return Sr()?t instanceof Node||t instanceof he(t).Node:!1}function $e(t){return Sr()?t instanceof Element||t instanceof he(t).Element:!1}function _i(t){return Sr()?t instanceof HTMLElement||t instanceof he(t).HTMLElement:!1}function wh(t){return!Sr()||typeof ShadowRoot>"u"?!1:t instanceof ShadowRoot||t instanceof he(t).ShadowRoot}function Ln(t){let{overflow:e,overflowX:i,overflowY:o,display:n}=Ye(t);return/auto|scroll|overlay|hidden|clip/.test(e+o+i)&&n!=="inline"&&n!=="contents"}function yh(t){return/^(table|td|th)$/.test(Uo(t))}function An(t){if(typeof t.matches!="function")return!1;for(let e=0;e<aa.length;)try{if(t.matches(aa[e]))return!0;e++}catch{aa.splice(e,1)}return!1}function Ho(t){let e=$e(t)?Ye(t):t;return bo(e.transform)||bo(e.translate)||bo(e.scale)||bo(e.rotate)||bo(e.perspective)||!Lr()&&(bo(e.backdropFilter)||bo(e.filter))||dm.test(e.willChange||"")||um.test(e.contain||"")}function xh(t){let e=Wi(t);for(;_i(e)&&!wo(e);){if(Ho(e))return e;if(An(e))return null;e=Wi(e)}return null}function Lr(){return la==null&&(la=typeof CSS<"u"&&CSS.supports&&CSS.supports("-webkit-backdrop-filter","none")),la}function wo(t){return/^(html|body|#document)$/.test(Uo(t))}function Ye(t){return he(t).getComputedStyle(t)}function Ar(t){return $e(t)?{scrollLeft:t.scrollLeft,scrollTop:t.scrollTop}:{scrollLeft:t.scrollX,scrollTop:t.scrollY}}function Wi(t){if(Uo(t)==="html")return t;let e=t.assignedSlot||t.parentNode||wh(t)&&t.host||li(t);return wh(e)?e.host:e}function kh(t){let e=Wi(t);return wo(e)?(t.ownerDocument||t).body||li(t):_i(e)&&Ln(e)?e:kh(e)}function bi(t,e,i){var o;e===void 0&&(e=[]),i===void 0&&(i=!0);let n=kh(t),r=n===((o=t.ownerDocument)==null?void 0:o.body)||n===li(t),s=he(n);if(r){let a=Er(s);return e.concat(s,s.visualViewport||[],n&&Ln(n)?n:[],a&&i?bi(a):[])}else return e.concat(n,bi(n,[],i))}function Er(t){return t.parent&&Object.getPrototypeOf(t.parent)?t.frameElement:null}var aa,dm,um,bo,la,_r=y(()=>{aa=[":popover-open",":modal"];dm=/transform|translate|scale|rotate|perspective|filter/,um=/paint|layout|strict|content/,bo=t=>!!t&&t!=="none"});function Lh(t){let e=Ye(t),i=parseFloat(e.width)||0,o=parseFloat(e.height)||0,n=_i(t),r=n?t.offsetWidth:i,s=n?t.offsetHeight:o,a=xn(i)!==r||xn(o)!==s;return a&&(i=r,o=s),{width:i,height:o,$:a}}function ha(t){return $e(t)?t:t.contextElement}function En(t){let e=ha(t);if(!_i(e))return Ei(1);let i=e.getBoundingClientRect(),{width:o,height:n,$:r}=Lh(e),s=(r?xn(i.width):i.width)/o,a=(r?xn(i.height):i.height)/n;return{x:s&&Number.isFinite(s)?s:1,y:a&&Number.isFinite(a)?a:1}}function Ah(t){let e=he(t);return!Lr()||!e.visualViewport?pm:{x:e.visualViewport.offsetLeft,y:e.visualViewport.offsetTop}}function mm(t,e,i){return e===void 0&&(e=!1),!!i&&e&&i===he(t)}function _n(t,e,i,o){e===void 0&&(e=!1),i===void 0&&(i=!1);let n=t.getBoundingClientRect(),r=ha(t),s=e&&(!o||$e(o))?En(o||t):Ei(1),a=mm(r,i,o)?Ah(r):Ei(0),l=(n.left+a.x)/s.x,h=(n.top+a.y)/s.y,d=n.width/s.x,p=n.height/s.y;if(r&&o){let b=he(r),w=$e(o)?he(o):o,v=b,_=Er(v);for(;_&&w!==v;){let m=En(_),C=_.getBoundingClientRect(),T=Ye(_),E=C.left+(_.clientLeft+parseFloat(T.paddingLeft))*m.x,$=C.top+(_.clientTop+parseFloat(T.paddingTop))*m.y;l*=m.x,h*=m.y,d*=m.x,p*=m.y,l+=E,h+=$,v=he(_),_=Er(v)}}return go({width:d,height:p,x:l,y:h})}function Tr(t){return t.currentCSSZoom||1}function zr(t,e){return e===void 0&&(e=t.getBoundingClientRect()),e.left+t.scrollLeft}function Eh(t,e){let i=t.getBoundingClientRect(),o=i.left+e.scrollLeft-zr(t,i),n=i.top+e.scrollTop;return{x:o,y:n}}function fm(t){let{elements:e,rect:i,offsetParent:o,strategy:n}=t,r=n==="fixed",s=li(o);if(o===s)return i;let a={scrollLeft:0,scrollTop:0},l=Ei(1),h=0,d=0,p=_i(o);if((p||!r)&&((Uo(o)!=="body"||Ln(s))&&(a=Ar(o)),p)){let w=_n(o);l=En(o),h=w.x+o.clientLeft*l.x,d=w.y+o.clientTop*l.y}let b=!p&&!r?Eh(s,a):Ei(0);return!$e(o)&&e&&(l=Ei(Tr(e.floating))),{width:i.width*l.x,height:i.height*l.y,x:i.x*l.x-a.scrollLeft*(p?l.x:1)+h+b.x,y:i.y*l.y-a.scrollTop*(p?l.y:1)+d+b.y}}function gm(t){return t.getClientRects?Array.from(t.getClientRects()):[]}function bm(t){let e=Ar(t),i=t.ownerDocument.body||t,o=gi(t.scrollWidth,t.clientWidth,i.scrollWidth,i.clientWidth),n=gi(t.scrollHeight,t.clientHeight,i.scrollHeight,i.clientHeight),r=-e.scrollLeft+zr(t),s=-e.scrollTop;return Ye(i).direction==="rtl"&&(r+=gi(t.clientWidth,i.clientWidth)-o),{width:o,height:n,x:r,y:s}}function vm(t,e,i){i===void 0&&(i="viewport");let o=i==="layoutViewport",n=he(t),r=li(t),s=n.visualViewport,a=r.clientWidth,l=r.clientHeight,h=0,d=0;if(s){let v=!Lr()||e==="fixed";o?v||(h=-s.offsetLeft,d=-s.offsetTop):(a=s.width,l=s.height,v&&(h=s.offsetLeft,d=s.offsetTop))}let p=r.getBoundingClientRect(),b=zr(r,p),w=n.document.compatMode==="BackCompat"?a-r.clientWidth:r.clientWidth-r.offsetWidth*Tr(r);if(b<=0&&w>0&&w/Tr(r.ownerDocument.body||r)<=wm){let v=Ye(r).scrollbarGutter;v&&v!=="auto"&&(a-=w)}return{width:a,height:l,x:h,y:d}}function ym(t,e){let i=_n(t,!0,e==="fixed"),o=i.top+t.clientTop,n=i.left+t.clientLeft,r=En(t),s=t.clientWidth*r.x,a=t.clientHeight*r.y,l=n*r.x,h=o*r.y;return{width:s,height:a,x:l,y:h}}function Ch(t,e,i){let o;if(e==="viewport"||e==="layoutViewport")o=vm(t,i,e);else if(e==="document")o=bm(li(t));else if($e(e))o=ym(e,i);else{let n=Ah(t);o={x:e.x-n.x,y:e.y-n.y,width:e.width,height:e.height}}return go(o)}function xm(t,e){let i=e.get(t);if(i)return i;let o=bi(t,[],!1).filter(a=>$e(a)&&!wo(a)),n=null,r=Ye(t).position==="fixed",s=r?Wi(t):t;for(;$e(s)&&!wo(s);){let a=Ye(s),l=Ho(s),h=n?n.position:r?"fixed":"";if(!l&&(h==="fixed"||h==="absolute"&&a.position==="static")?o=o.filter(p=>p!==s):n=a,An(s)){let p=bi(s,[],!1);o=o.filter(b=>!p.includes(b));break}s=Wi(s)}return e.set(t,o),o}function km(t){let{element:e,boundary:i,rootBoundary:o,strategy:n}=t,s=[...i==="clippingAncestors"?An(e)?[]:xm(e,this._c):[].concat(i),o],a=Ch(e,s[0],n),l=a.top,h=a.right,d=a.bottom,p=a.left;for(let b=1;b<s.length;b++){let w=Ch(e,s[b],n);l=gi(w.top,l),h=Ai(w.right,h),d=Ai(w.bottom,d),p=gi(w.left,p)}return{width:h-p,height:d-l,x:p,y:l}}function Cm(t){let{width:e,height:i}=Lh(t);return{width:e,height:i}}function Sm(t,e,i,o){let n=_i(e),r=li(e),s=i==="fixed",a=_n(t,!0,s,e),l={scrollLeft:0,scrollTop:0},h=0,d=0;if((n||!s)&&((Uo(e)!=="body"||Ln(r))&&(l=Ar(e)),n)){let w=_n(e,!0,s,e);h=w.x+e.clientLeft,d=w.y+e.clientTop}n||(h=zr(r));let p=!n&&!s?Eh(r,l):Ei(0),b=$e(e)?1:Tr(o);return{x:(a.left+l.scrollLeft-h-p.x)/b,y:(a.top+l.scrollTop-d-p.y)/b,width:a.width/b,height:a.height/b}}function ca(t){return Ye(t).position==="static"}function Sh(t,e){if(!_i(t)||Ye(t).position==="fixed")return null;if(e)return e(t);let i=t.offsetParent;return li(t)===i&&(i=i.ownerDocument.body),i}function _h(t,e){let i=he(t);if(An(t))return i;if(!_i(t)){let n=Wi(t);for(;n&&!wo(n);){if($e(n)&&!ca(n))return n;n=Wi(n)}return i}let o=Sh(t,e);for(;o&&yh(o)&&ca(o);)o=Sh(o,e);return o&&wo(o)&&ca(o)&&!Ho(o)?i:o||xh(t)||i}function Am(t){return Ye(t).direction==="rtl"}function Th(t,e){return t.x===e.x&&t.y===e.y&&t.width===e.width&&t.height===e.height}function Em(t,e,i){let o=null,n,r=li(t);function s(){var d;clearTimeout(n),(d=o)==null||d.disconnect(),o=null}function a(d,p){d===void 0&&(d=!1),p===void 0&&(p=1),s();let b=t.getBoundingClientRect(),{left:w,top:v,width:_,height:m}=b;if(d||e(),!_||!m)return;let C=kn(v),T=kn(r.clientWidth-(w+_)),E=kn(r.clientHeight-(v+m)),$=kn(w),k={rootMargin:-C+"px "+-T+"px "+-E+"px "+-$+"px",threshold:Cn(0,p,1)||1},z=!0;function M(I){let R=I[0].intersectionRatio;if(!Th(b,t.getBoundingClientRect()))return a();if(R!==p){if(!z)return a();R?a(!1,R):n=setTimeout(()=>{a(!1,1e-7)},1e3)}z=!1}try{o=new IntersectionObserver(M,{...k,root:r.ownerDocument})}catch{o=new IntersectionObserver(M,k)}o.observe(t)}let l=he(t),h=()=>a(i);return l.addEventListener("resize",h),a(!0),()=>{l.removeEventListener("resize",h),s()}}function $r(t,e,i,o){o===void 0&&(o={});let{ancestorScroll:n=!0,ancestorResize:r=!0,elementResize:s=typeof ResizeObserver=="function",layoutShift:a=typeof IntersectionObserver=="function",animationFrame:l=!1}=o,h=ha(t),d=n||r?[...h?bi(h):[],...e?bi(e):[]]:[];d.forEach(S=>{n&&S.addEventListener("scroll",i),r&&S.addEventListener("resize",i)});let p=h&&a?Em(h,i,r):null,b=-1,w=null,v=-1,_=-1,m=!1;s&&(w=new ResizeObserver(S=>{let k=!1,z=!1;S.forEach(M=>{let{target:I,contentRect:R}=M;if(I!==e){k=!0,z=!0;return}m&&(m=!1,k=!0);let{width:N,height:G}=R;(N!==v||G!==_)&&(k=!0),v=N,_=G}),k&&(w&&e&&(w.unobserve(e),cancelAnimationFrame(b),b=requestAnimationFrame(()=>{var M;(M=w)==null||M.observe(e)}),m=z),i())}),h&&!l&&w.observe(h),e&&w.observe(e));let C,T=null,E=!1;l&&$();function $(){let S=_n(t);T&&!Th(T,S)&&i(),T=S,E||(C=requestAnimationFrame($))}return i(),()=>{var S;d.forEach(k=>{n&&k.removeEventListener("scroll",i),r&&k.removeEventListener("resize",i)}),p?.(),(S=w)==null||S.disconnect(),w=null,l&&(E=!0,cancelAnimationFrame(C))}}var pm,wm,Lm,Tn,Ir,Rr,Or,da,zh,Mr,ua=y(()=>{bh();Cr();_r();_r();pm=Ei(0);wm=25;Lm=async function(t){let e=this.getOffsetParent||_h,i=this.getDimensions,o=await i(t.floating);return{reference:Sm(t.reference,await e(t.floating),t.strategy,t.floating),floating:{x:0,y:0,width:o.width,height:o.height}}};Tn={convertOffsetParentRelativeRectToViewportRelativeRect:fm,getDocumentElement:li,getClippingRect:km,getOffsetParent:_h,getElementRects:Lm,getClientRects:gm,getDimensions:Cm,getScale:En,isElement:$e,isRTL:Am};Ir=mh,Rr=fh,Or=ph,da=gh,zh=uh,Mr=(t,e,i)=>{let o=new Map,n=i??{},r={...Tn,...n.platform,_c:o};return dh(t,e,{...n,platform:r})}});var pa,ie,$h=y(()=>{ia();oa();na();ge();be();we();ve();ei();Li();le();Te();Jt();It();Mt();yt();ut();ua();K();qt();pa=new Set,ie=class extends ht{constructor(){super(...arguments),this.submenuCleanups=new Map,this.localize=new _t(this),this.userTypedQuery="",this.openSubmenuStack=[],this.originalTrigger=null,this.open=!1,this.size="m",this.placement="bottom-start",this.distance=0,this.skidding=0,this.handleDocumentKeyDown=t=>{let e=this.localize.dir()==="rtl";if(t.key==="Escape"&&this.open&&Be(this)){let d=this.getTrigger();t.preventDefault(),t.stopPropagation(),this.originalTrigger=d,this.open=!1;return}let i=[...vn()].find(d=>d.localName==="wa-dropdown-item"),o=i?.localName==="wa-dropdown-item",n=this.getCurrentSubmenuItem(),r=!!n,s=r?this.getSubmenuItems(n):this.getItems(),a=s.find(d=>d===i)??s.find(d=>d.active),l=a?s.indexOf(a):-1,h;if(t.key==="ArrowUp"&&(t.preventDefault(),t.stopPropagation(),l>0?h=s[l-1]:h=s[s.length-1]),t.key==="ArrowDown"&&(t.preventDefault(),t.stopPropagation(),l!==-1&&l<s.length-1?h=s[l+1]:h=s[0]),t.key===(e?"ArrowLeft":"ArrowRight")&&o&&a&&a.hasSubmenu){t.preventDefault(),t.stopPropagation(),a.submenuOpen=!0,this.addToSubmenuStack(a),setTimeout(()=>{let d=this.getSubmenuItems(a);d.length>0&&(d.forEach((p,b)=>p.active=b===0),d[0].focus({preventScroll:!0}))},0);return}if(t.key===(e?"ArrowRight":"ArrowLeft")&&r){t.preventDefault(),t.stopPropagation();let d=this.removeFromSubmenuStack();d&&(d.submenuOpen=!1,setTimeout(()=>{d.focus({preventScroll:!0}),d.active=!0,(d.slot==="submenu"?this.getSubmenuItems(d.parentElement):this.getItems()).forEach(b=>{b!==d&&(b.active=!1)})},0));return}if((t.key==="Home"||t.key==="End")&&(t.preventDefault(),t.stopPropagation(),h=t.key==="Home"?s[0]:s[s.length-1]),t.key==="Tab"&&(this.open=!1),t.key.length===1&&!(t.metaKey||t.ctrlKey||t.altKey)&&!(t.key===" "&&this.userTypedQuery==="")&&(clearTimeout(this.userTypedTimeout),this.userTypedTimeout=setTimeout(()=>{this.userTypedQuery=""},1e3),this.userTypedQuery+=t.key,s.some(d=>{let p=(d.textContent||"").trim().toLowerCase(),b=this.userTypedQuery.trim().toLowerCase();return p.startsWith(b)?(h=d,!0):!1})),h){t.preventDefault(),t.stopPropagation(),s.forEach(d=>d.active=d===h),h.focus({preventScroll:!0}),h.scrollIntoView({block:"nearest"});return}(t.key==="Enter"||t.key===" "&&this.userTypedQuery==="")&&o&&a&&(t.preventDefault(),t.stopPropagation(),a.hasSubmenu?(a.submenuOpen=!0,this.addToSubmenuStack(a),setTimeout(()=>{let d=this.getSubmenuItems(a);d.length>0&&(d.forEach((p,b)=>p.active=b===0),d[0].focus({preventScroll:!0}))},0)):this.makeSelection(a,t))},this.handleDocumentPointerDown=t=>{t.composedPath().some(o=>o instanceof HTMLElement?o===this||o.closest('wa-dropdown, [part="submenu"]'):!1)||(this.open=!1)},this.handleGlobalMouseMove=t=>{let e=this.getCurrentSubmenuItem();if(!e?.submenuOpen||!e.submenuElement)return;let i=e.submenuElement.getBoundingClientRect(),o=this.isSubmenuOnLeft(e),n=o?i.right:i.left,r=o?Math.max(t.clientX,n):Math.min(t.clientX,n),s=Math.max(i.top,Math.min(t.clientY,i.bottom));e.submenuElement.style.setProperty("--safe-triangle-cursor-x",`${r}px`),e.submenuElement.style.setProperty("--safe-triangle-cursor-y",`${s}px`);let a=t.composedPath(),l=()=>e.matches(":hover"),h=()=>!!e.submenuElement?.matches(":hover"),d=l()||!!a.find(b=>b===e),p=h()||!!a.find(b=>b instanceof HTMLElement&&b.closest('[part="submenu"]')===e.submenuElement);!d&&!p&&setTimeout(()=>{!l()&&!h()&&(e.submenuOpen=!1)},100)}}handleSizeChange(){ke(this.localName,this.size)}connectedCallback(){super.connectedCallback(),this.hasUpdated&&this.open&&this.addOpenListeners()}disconnectedCallback(){super.disconnectedCallback(),clearInterval(this.userTypedTimeout),this.closeAllSubmenus(),this.submenuCleanups.forEach(t=>t()),this.submenuCleanups.clear(),document.removeEventListener("mousemove",this.handleGlobalMouseMove),document.removeEventListener("keydown",this.handleDocumentKeyDown),document.removeEventListener("pointerdown",this.handleDocumentPointerDown),ye(this)}firstUpdated(t){super.firstUpdated(t),this.syncAriaAttributes()}async updated(t){if(t.has("open")){let e=t.get("open");if(e===this.open||e===void 0&&this.open===!1)return;this.customStates.set("open",this.open),this.open?await this.showMenu():await this.hideMenu()}t.has("size")&&this.syncItemSizes()}getItems(t=!1){let e=(this.defaultSlot?.assignedElements({flatten:!0})??[]).filter(i=>i.localName==="wa-dropdown-item");return t?e:e.filter(i=>!i.disabled)}getSubmenuItems(t,e=!1){let i=t.shadowRoot?.querySelector('slot[name="submenu"]')||t.querySelector('slot[name="submenu"]');if(!i)return[];let o=i.assignedElements({flatten:!0}).filter(n=>n.localName==="wa-dropdown-item");return e?o:o.filter(n=>!n.disabled)}syncItemSizes(){(this.defaultSlot?.assignedElements({flatten:!0})??[]).filter(e=>e.localName==="wa-dropdown-item").forEach(e=>e.size=this.size)}addToSubmenuStack(t){let e=this.openSubmenuStack.indexOf(t);e!==-1?this.openSubmenuStack=this.openSubmenuStack.slice(0,e+1):this.openSubmenuStack.push(t)}removeFromSubmenuStack(){return this.openSubmenuStack.pop()}getCurrentSubmenuItem(){let t=this.openSubmenuStack.findIndex(e=>!e.submenuOpen||!e.isConnected);return t!==-1&&this.openSubmenuStack.splice(t).forEach(e=>e.submenuOpen=!1),this.openSubmenuStack[this.openSubmenuStack.length-1]}closeAllSubmenus(){[...this.getItems(!0),...this.openSubmenuStack].forEach(e=>e.submenuOpen=!1),this.openSubmenuStack=[]}getTrigger(){return this.querySelector('[slot="trigger"]')}async showMenu(){if(!this.getTrigger()||!this.popup||!this.menu)return;let e=[...vn()].pop(),i=new Me;if(this.dispatchEvent(i),i.defaultPrevented){this.open=!1;return}if(this.popup.active&&!this.menu.classList.contains("hide"))return;pa.forEach(h=>h.open=!1),this.popup.active=!0,this.open=!0,this.addOpenListeners(),this.syncAriaAttributes(),this.menu.classList.remove("hide");let o=Xt(this.menu,"show");if(await this.popup.updateComplete,await new Promise(h=>requestAnimationFrame(()=>h())),!this.open||!this.isConnected)return;let n=this.getCurrentSubmenuItem(),r=n?this.getSubmenuItems(n):this.getItems(),s=this.defaultSlot.assignedElements({flatten:!0}),a=[...vn()],l=a.find(h=>h instanceof HTMLElement&&h.closest("wa-dropdown")===this&&!h.matches(":disabled, [disabled]")&&s.some(d=>d.contains(h)));if(l||a.pop()===e){let h=l??r[0];r.forEach(d=>d.active=d===h),l||r[0]?.focus({preventScroll:!0})}await o,!(!this.open||!this.isConnected)&&this.dispatchEvent(new Fe)}async hideMenu(){if(!this.popup||!this.menu)return;let t=new Pe({source:this});if(this.dispatchEvent(t),t.defaultPrevented){this.open=!0,this.originalTrigger=null;return}this.closeAllSubmenus();let e=this.originalTrigger;this.originalTrigger=null,this.open=!1,pa.delete(this),ye(this),this.syncAriaAttributes(),document.removeEventListener("keydown",this.handleDocumentKeyDown),document.removeEventListener("pointerdown",this.handleDocumentPointerDown),document.removeEventListener("mousemove",this.handleGlobalMouseMove),this.menu.classList.remove("show"),await Xt(this.menu,"hide"),!this.open&&(this.popup.active=this.open,this.dispatchEvent(new De),e?.focus({preventScroll:!0}))}addOpenListeners(){pa.add(this),pi(this),document.addEventListener("keydown",this.handleDocumentKeyDown),document.addEventListener("pointerdown",this.handleDocumentPointerDown),document.addEventListener("mousemove",this.handleGlobalMouseMove)}handleMenuClick(t){let e=t.target.closest("wa-dropdown-item");if(!(!e||e.disabled)){if(e.hasSubmenu){e.submenuOpen||(e.submenuOpen=!0),t.stopPropagation();return}this.makeSelection(e,t)}}async handleMenuSlotChange(){let t=this.getItems(!0);await Promise.all(t.map(o=>o.updateComplete)),this.syncItemSizes();let e=t.some(o=>o.type==="checkbox"),i=t.some(o=>o.hasSubmenu);t.forEach((o,n)=>{o.setAttribute("aria-posinset",String(n+1)),o.setAttribute("aria-setsize",String(t.length)),o.active=n===0,o.checkboxAdjacent=e,o.submenuAdjacent=i})}handleTriggerClick(){this.open=!this.open}handleSubmenuOpening(t){let e=t.detail.item,i=t.composedPath(),o=i.slice(0,i.indexOf(this)).filter(n=>n instanceof Element&&n.localName==="wa-dropdown-item").reverse();o.every((n,r)=>this.openSubmenuStack[r]===n)||(this.openSubmenuStack.filter(n=>!o.includes(n)).forEach(n=>n.submenuOpen=!1),this.openSubmenuStack=o),this.setupSubmenuPosition(e),this.processSubmenuItems(e)}setupSubmenuPosition(t){if(!t.submenuElement)return;this.cleanupSubmenuPosition(t);let e=$r(t,t.submenuElement,()=>this.positionSubmenu(t));this.submenuCleanups.set(t,e);let i=t.submenuElement.querySelector('slot[name="submenu"]');i&&(i.removeEventListener("slotchange",ie.handleSubmenuSlotChange),i.addEventListener("slotchange",ie.handleSubmenuSlotChange),ie.handleSubmenuSlotChange({target:i}))}static handleSubmenuSlotChange(t){let e=t.target;if(!e)return;let i=e.assignedElements().filter(r=>r.localName==="wa-dropdown-item");if(i.length===0)return;let o=i.some(r=>r.hasSubmenu),n=i.some(r=>r.type==="checkbox");i.forEach(r=>{r.submenuAdjacent=o,r.checkboxAdjacent=n})}processSubmenuItems(t){if(!t.submenuElement)return;let e=this.getSubmenuItems(t,!0),i=e.some(o=>o.hasSubmenu);e.forEach(o=>{o.submenuAdjacent=i})}cleanupSubmenuPosition(t){let e=this.submenuCleanups.get(t);e&&(e(),this.submenuCleanups.delete(t))}positionSubmenu(t){if(!t.submenuElement)return;let i=this.localize.dir()==="rtl"?"left-start":"right-start";Mr(t,t.submenuElement,{placement:i,middleware:[Ir({mainAxis:0,crossAxis:-5}),Or({fallbackStrategy:"bestFit"}),Rr({padding:8,crossAxis:!0})]}).then(({x:o,y:n,placement:r})=>{t.submenuElement.setAttribute("data-placement",r),Object.assign(t.submenuElement.style,{left:`${o}px`,top:`${n}px`}),this.updateSafeTriangleCoordinates(t)})}isSubmenuOnLeft(t){return t.submenuElement.getAttribute("data-placement")?.startsWith("left")??!1}updateSafeTriangleCoordinates(t){if(!t.submenuElement||!t.submenuOpen)return;if(document.activeElement?.matches(":focus-visible")){t.submenuElement.style.setProperty("--safe-triangle-visible","none");return}t.submenuElement.style.setProperty("--safe-triangle-visible","block");let i=t.submenuElement.getBoundingClientRect(),o=this.isSubmenuOnLeft(t)?i.right:i.left;t.submenuElement.style.setProperty("--safe-triangle-submenu-start-x",`${o}px`),t.submenuElement.style.setProperty("--safe-triangle-submenu-start-y",`${i.top}px`),t.submenuElement.style.setProperty("--safe-triangle-submenu-end-x",`${o}px`),t.submenuElement.style.setProperty("--safe-triangle-submenu-end-y",`${i.bottom}px`)}makeSelection(t,e){let i=this.getTrigger();if(t.disabled)return;t.type==="checkbox"&&(t.checked=!t.checked);let o=new th({item:t});this.dispatchEvent(o),o.defaultPrevented||(t.navigate(e),this.open=!1,i?.focus({preventScroll:!0}))}async syncAriaAttributes(){let t=this.getTrigger(),e;t&&(t.localName==="wa-button"?(await customElements.whenDefined("wa-button"),await t.updateComplete,e=t.shadowRoot.querySelector('[part~="button"]')):e=t,e.hasAttribute("id")||e.setAttribute("id",qo("wa-dropdown-trigger-")),e.setAttribute("aria-haspopup","menu"),e.setAttribute("aria-expanded",this.open?"true":"false"),this.menu?.setAttribute("aria-expanded","false"))}render(){let t=this.didSSR&&!this.hasUpdated?this.open:this.popup?.active;return P`
      <wa-popup
        placement=${this.placement}
        distance=${this.distance}
        skidding=${this.skidding}
        ?active=${t}
        flip
        flip-fallback-strategy="best-fit"
        shift
        shift-padding="10"
        auto-size="both"
        auto-size-padding="10"
      >
        <slot
          name="trigger"
          slot="anchor"
          @click=${this.handleTriggerClick}
          @slotchange=${this.syncAriaAttributes}
        ></slot>
        <div
          id="menu"
          part="menu"
          role="menu"
          tabindex="-1"
          aria-orientation="vertical"
          @click=${this.handleMenuClick}
          @submenu-opening=${this.handleSubmenuOpening}
        >
          <slot @slotchange=${this.handleMenuSlotChange}></slot>
        </div>
      </wa-popup>
    `}};ie.css=[Ue,eh];u([j("slot:not([name])")],ie.prototype,"defaultSlot",2);u([j("#menu")],ie.prototype,"menu",2);u([j("wa-popup")],ie.prototype,"popup",2);u([f({type:Boolean,reflect:!0})],ie.prototype,"open",2);u([f({reflect:!0})],ie.prototype,"size",2);u([st("size")],ie.prototype,"handleSizeChange",1);u([f({reflect:!0})],ie.prototype,"placement",2);u([f({type:Number})],ie.prototype,"distance",2);u([f({type:Number})],ie.prototype,"skidding",2);ie=u([at("wa-dropdown")],ie)});var Ih,Pr=y(()=>{K();Ih=Y`
  :host {
    display: flex;
    position: relative;
    align-items: center;
    padding: 0.5em 1em;
    border-radius: var(--wa-border-radius-s);
    isolation: isolate;
    color: var(--wa-color-text-normal);
    line-height: var(--wa-line-height-condensed);
    cursor: pointer;
    transition:
      var(--wa-transition-fast) background-color var(--wa-transition-easing),
      var(--wa-transition-fast) color var(--wa-transition-easing);
  }

  @media (hover: hover) {
    :host(:hover:not(:state(disabled))) {
      background-color: var(--wa-color-neutral-fill-normal);
    }
  }

  :host(:state(submenu-open)) {
    background-color: var(--wa-color-neutral-fill-normal);
  }

  :host(:focus-visible) {
    z-index: 1;
    outline: var(--wa-focus-ring);
    background-color: var(--wa-color-neutral-fill-normal);
  }

  :host(:state(disabled)),
  :host([disabled]) {
    opacity: 0.5;
    cursor: not-allowed;
  }

  /* Danger variant */
  :host([variant='danger']),
  :host([variant='danger']) #details {
    color: var(--wa-color-danger-on-quiet);
  }

  @media (hover: hover) {
    :host([variant='danger']:hover) {
      background-color: var(--wa-color-danger-fill-normal);
      color: var(--wa-color-danger-on-normal);
    }
  }

  :host([variant='danger']:state(submenu-open)),
  :host([variant='danger']:focus-visible) {
    background-color: var(--wa-color-danger-fill-normal);
    color: var(--wa-color-danger-on-normal);
  }

  :host([checkbox-adjacent]) {
    padding-inline-start: 2em;
  }

  /* Only add padding when item actually has a submenu */
  :host([submenu-adjacent]:not(:state(has-submenu))) #details {
    padding-inline-end: 0;
  }

  :host(:state(has-submenu)[submenu-adjacent]) #details {
    padding-inline-end: 1.75em;
  }

  /* The link only exists to be clicked programmatically. */
  #link {
    display: none;
  }

  /* The start margin cancels the check's width (1.25em) and end margin, so checked and unchecked items line up */
  #check {
    visibility: hidden;
    margin-inline-start: -1.75em;
    margin-inline-end: 0.5em;
    font-size: var(--wa-font-size-smaller);
  }

  :host(:state(checked)) #check {
    visibility: visible;
  }

  #icon ::slotted(*) {
    display: flex;
    flex: 0 0 auto;
    align-items: center;
    margin-inline-end: 0.75em !important;
    font-size: var(--wa-font-size-smaller);
  }

  #label {
    flex: 1 1 auto;
    min-width: 0;
  }

  #details {
    display: flex;
    flex: 0 0 auto;
    align-items: center;
    justify-content: end;
    color: var(--wa-color-text-quiet);
    font-size: var(--wa-font-size-smaller) !important;
  }

  #details ::slotted(*) {
    margin-inline-start: 2em !important;
  }

  /* Submenu indicator icon */
  #submenu-indicator {
    position: absolute;
    inset-inline-end: 1em;
    color: var(--wa-color-neutral-on-quiet);
    font-size: var(--wa-font-size-smaller);
  }

  /* Flip chevron icon when RTL */
  :host(:dir(rtl)) #submenu-indicator {
    transform: scaleX(-1);
  }

  /* Submenu styles */
  #submenu {
    display: flex;
    z-index: 10;
    position: absolute;
    top: 0;
    left: 0;
    flex-direction: column;
    width: max-content;
    margin: 0;
    padding: 0.25em;
    border: var(--wa-border-style) var(--wa-border-width-s) var(--wa-color-surface-border);
    border-radius: var(--wa-border-radius-m);
    background-color: var(--wa-color-surface-raised);
    box-shadow: var(--wa-shadow-m);
    color: var(--wa-color-text-normal);
    text-align: start;
    user-select: none;

    /* Override default popover styles */
    &[popover] {
      margin: 0;
      inset: auto;
      padding: 0.25em;
      overflow: visible;
      border-radius: var(--wa-border-radius-m);
    }

    &.show {
      animation: submenu-show var(--show-duration, var(--wa-transition-fast)) ease;
    }

    &.hide {
      animation: submenu-show var(--hide-duration, var(--wa-transition-fast)) ease reverse;
    }

    /* Submenu placement transform origins */
    &[data-placement^='top'] {
      transform-origin: bottom;
    }

    &[data-placement^='bottom'] {
      transform-origin: top;
    }

    &[data-placement^='left'] {
      transform-origin: right;
    }

    &[data-placement^='right'] {
      transform-origin: left;
    }

    &[data-placement='left-start'] {
      transform-origin: right top;
    }

    &[data-placement='left-end'] {
      transform-origin: right bottom;
    }

    &[data-placement='right-start'] {
      transform-origin: left top;
    }

    &[data-placement='right-end'] {
      transform-origin: left bottom;
    }

    /* Safe triangle styling */
    &::before {
      display: none;
      z-index: 9;
      position: fixed;
      top: 0;
      right: 0;
      bottom: 0;
      left: 0;
      background-color: transparent;
      content: '';
      clip-path: polygon(
        var(--safe-triangle-cursor-x, 0) var(--safe-triangle-cursor-y, 0),
        var(--safe-triangle-submenu-start-x, 0) var(--safe-triangle-submenu-start-y, 0),
        var(--safe-triangle-submenu-end-x, 0) var(--safe-triangle-submenu-end-y, 0)
      );
      pointer-events: auto; /* Enable mouse events on the triangle */
    }

    &[data-visible]::before {
      display: block;
    }
  }

  ::slotted(wa-dropdown-item) {
    font-size: inherit;
  }

  ::slotted(wa-divider) {
    --spacing: 0.25em;
  }

  @keyframes submenu-show {
    from {
      scale: 0.9;
      opacity: 0;
    }
    to {
      scale: 1;
      opacity: 1;
    }
  }
`});var Pt,ma=y(()=>{Pr();le();xe();Jt();It();yt();ut();K();qt();ho();Pt=class extends ht{constructor(){super(...arguments),this.hasSlotController=new Ne(this,"[default]","start","end"),this.active=!1,this.variant="default",this.size="m",this.checkboxAdjacent=!1,this.submenuAdjacent=!1,this.type="normal",this.checked=!1,this.disabled=!1,this.submenuOpen=!1,this.hasSubmenu=!1,this.handleSlotChange=()=>{this.hasSubmenu=this.hasSlotController.test("submenu"),this.updateHasSubmenuState(),this.hasSubmenu?(this.setAttribute("aria-haspopup","menu"),this.setAttribute("aria-expanded",this.submenuOpen?"true":"false")):(this.removeAttribute("aria-haspopup"),this.removeAttribute("aria-expanded"))},this.handleHostClick=t=>{this.disabled&&(t.preventDefault(),t.stopImmediatePropagation())},this.handleClick=t=>{this.disabled&&(t.preventDefault(),t.stopImmediatePropagation())},this.handlePointerEnter=t=>{t.pointerType==="mouse"&&this.hasSubmenu&&!this.disabled&&(this.notifyParentOfOpening(),this.submenuOpen=!0)}}handleSizeChange(){ke(this.localName,this.size)}connectedCallback(){super.connectedCallback(),this.addEventListener?.("click",this.handleHostClick),this.addEventListener?.("pointerenter",this.handlePointerEnter),this.shadowRoot?.addEventListener?.("click",this.handleClick,{capture:!0}),this.shadowRoot?.addEventListener?.("slotchange",this.handleSlotChange)}disconnectedCallback(){super.disconnectedCallback(),this.closeSubmenu(),this.removeEventListener?.("click",this.handleHostClick),this.removeEventListener?.("pointerenter",this.handlePointerEnter),this.shadowRoot?.removeEventListener?.("click",this.handleClick,{capture:!0}),this.shadowRoot?.removeEventListener?.("slotchange",this.handleSlotChange)}firstUpdated(t){super.firstUpdated(t),this.setAttribute("tabindex","-1"),this.hasSubmenu=this.hasSlotController.test("submenu"),this.updateHasSubmenuState()}updated(t){t.has("active")&&(this.setAttribute("tabindex",this.active?"0":"-1"),this.customStates.set("active",this.active)),t.has("checked")&&(this.type==="checkbox"?this.setAttribute("aria-checked",this.checked?"true":"false"):this.removeAttribute("aria-checked"),this.customStates.set("checked",this.checked)),t.has("disabled")&&(this.setAttribute("aria-disabled",this.disabled?"true":"false"),this.customStates.set("disabled",this.disabled)),t.has("type")&&(this.type==="checkbox"?(this.setAttribute("role","menuitemcheckbox"),this.setAttribute("aria-checked",this.checked?"true":"false")):(this.setAttribute("role","menuitem"),this.removeAttribute("aria-checked"))),(t.has("href")||t.has("hasSubmenu"))&&this.customStates.set("link",this.isLink()),t.has("submenuOpen")&&(this.customStates.set("submenu-open",this.submenuOpen),this.submenuOpen?this.openSubmenu():this.closeSubmenu())}updateHasSubmenuState(){this.customStates.set("has-submenu",this.hasSubmenu)}async openSubmenu(){let t=this.submenuElement;!this.hasSubmenu||!t||!this.isConnected||(this.notifyParentOfOpening(),t.classList.remove("hide"),t.showPopover?.(),t.hidden=!1,t.setAttribute("data-visible",""),this.submenuOpen=!0,this.setAttribute("aria-expanded","true"),await Xt(t,"show"),this.submenuOpen&&setTimeout(()=>{if(this.closest("wa-dropdown-item:not([submenuopen])")||this.hasFocusInSubmenu())return;let e=this.getSubmenuItems();e.length>0&&(e.forEach((i,o)=>i.active=o===0),e[0].focus({preventScroll:!0}))},0))}notifyParentOfOpening(){let t=new CustomEvent("submenu-opening",{bubbles:!0,composed:!0,detail:{item:this}});this.dispatchEvent(t);let e=this.parentElement;e&&[...e.children].filter(o=>o!==this&&o.localName==="wa-dropdown-item"&&o.getAttribute("slot")===this.getAttribute("slot")&&o.submenuOpen).forEach(o=>{o.submenuOpen=!1})}async closeSubmenu(){let t=this.submenuElement;!this.hasSubmenu||!t||(this.submenuOpen=!1,this.setAttribute("aria-expanded","false"),this.hasFocusInSubmenu()&&this.focus({preventScroll:!0}),t.hidden||(await Xt(t,"hide"),this.submenuOpen||(t.hidden=!0,t.removeAttribute("data-visible"),t.isConnected&&t.hidePopover?.())))}hasFocusInSubmenu(){return this.getSubmenuItems().some(t=>t.contains(t.getRootNode().activeElement))}isLink(){return!!this.href&&!this.hasSubmenu}navigate(t){let e=this.linkElement;if(!this.isLink()||this.disabled||!e)return;let i=!1,o=()=>{i||(i=!0,t?.type&&window.removeEventListener(t.type,n),!(t instanceof MouseEvent&&t.defaultPrevented)&&e.dispatchEvent(new MouseEvent("click",{bubbles:!1,cancelable:!0,composed:!1,altKey:t?.altKey??!1,ctrlKey:t?.ctrlKey??!1,metaKey:t?.metaKey??!1,shiftKey:t?.shiftKey??!1})))},n=r=>{r===t&&o()};if(!t||!t.bubbles||t.eventPhase===Event.NONE){o();return}window.addEventListener(t.type,n),setTimeout(o)}getSubmenuItems(){return(this.submenuElement?.querySelector('slot[name="submenu"]')?.assignedElements({flatten:!0})??[]).filter(e=>e.localName==="wa-dropdown-item"&&!e.disabled)}render(){return P`
      ${this.href?P`
            <a
              id="link"
              href=${this.href}
              target=${lt(this.target)}
              rel=${lt(this.rel)}
              download=${lt(this.download)}
              tabindex="-1"
              aria-hidden="true"
            ></a>
          `:""}
      ${this.type==="checkbox"?P`
            <wa-icon
              id="check"
              part="checkmark"
              exportparts="svg:checkmark__svg"
              library="system"
              name="check"
            ></wa-icon>
          `:""}

      <span id="icon" part="icon">
        <slot name="icon"></slot>
      </span>

      <span id="label" part="label">
        <slot></slot>
      </span>

      <span id="details" part="details">
        <slot name="details"></slot>
      </span>

      ${this.hasSubmenu?P`
            <wa-icon
              id="submenu-indicator"
              part="submenu-icon"
              exportparts="svg:submenu-icon__svg"
              library="system"
              name="chevron-right"
            ></wa-icon>
          `:""}
      ${this.hasSubmenu?P`
            <div
              id="submenu"
              part="submenu"
              popover="manual"
              role="menu"
              tabindex="-1"
              aria-orientation="vertical"
              hidden
            >
              <slot name="submenu"></slot>
            </div>
          `:P`<slot name="submenu" hidden></slot>`}
    `}};Pt.css=Ih;u([j("#submenu")],Pt.prototype,"submenuElement",2);u([j("#link")],Pt.prototype,"linkElement",2);u([f({type:Boolean})],Pt.prototype,"active",2);u([f({reflect:!0})],Pt.prototype,"variant",2);u([f({reflect:!0})],Pt.prototype,"size",2);u([st("size")],Pt.prototype,"handleSizeChange",1);u([f({attribute:"checkbox-adjacent",type:Boolean,reflect:!0})],Pt.prototype,"checkboxAdjacent",2);u([f({attribute:"submenu-adjacent",type:Boolean,reflect:!0})],Pt.prototype,"submenuAdjacent",2);u([f()],Pt.prototype,"value",2);u([f({reflect:!0})],Pt.prototype,"type",2);u([f({type:Boolean})],Pt.prototype,"checked",2);u([f({type:Boolean,reflect:!0})],Pt.prototype,"disabled",2);u([f({type:Boolean,reflect:!0})],Pt.prototype,"submenuOpen",2);u([f({reflect:!0})],Pt.prototype,"href",2);u([f()],Pt.prototype,"target",2);u([f()],Pt.prototype,"rel",2);u([f()],Pt.prototype,"download",2);u([Et()],Pt.prototype,"hasSubmenu",2);Pt=u([at("wa-dropdown-item")],Pt)});var Rh,zn=y(()=>{Rh=class extends Event{constructor(){super("wa-reposition",{bubbles:!0,cancelable:!1,composed:!0})}}});var Oh,$n=y(()=>{K();Oh=Y`
  :host {
    --arrow-color: black;
    --arrow-size: var(--wa-tooltip-arrow-size);
    --popup-border-width: 0px;
    --show-duration: var(--wa-transition-fast);
    --hide-duration: var(--wa-transition-fast);

    /*
     * These properties are computed to account for the arrow's dimensions after being rotated 45º. The constant
     * 0.7071 is derived from sin(45) to calculate the length of the arrow after rotation.
     *
     * The diamond will be translated inward by --arrow-base-offset, the border thickness, to centralise it on
     * the inner edge of the popup border. This also means we need to increase the size of the arrow by the
     * same amount to compensate.
     *
     * A diamond shaped clipping mask is used to avoid overlap of popup content. This extends slightly inward so
     * the popup border is covered with no sub-pixel rounding artifacts. The diamond corners are mitred at 22.5º
     * to properly merge any arrow border with the popup border. The constant 1.4142 is derived from 1 + tan(22.5).
     *
     */
    --arrow-base-offset: var(--popup-border-width);
    --arrow-size-diagonal: calc((var(--arrow-size) + var(--arrow-base-offset)) * 0.7071);
    --arrow-padding-offset: calc(var(--arrow-size-diagonal) - var(--arrow-size));
    --arrow-size-div: calc(var(--arrow-size-diagonal) * 2);
    --arrow-clipping-corner: calc(var(--arrow-base-offset) * 1.4142);

    display: contents;
  }

  .popup {
    position: absolute;
    isolation: isolate;
    max-width: var(--auto-size-available-width, none);
    max-height: var(--auto-size-available-height, none);

    /* Clear UA styles for [popover] */
    :where(&) {
      inset: unset;
      padding: unset;
      margin: unset;
      width: unset;
      height: unset;
      color: unset;
      background: unset;
      border: unset;
      overflow: unset;
    }
  }

  .popup-fixed {
    position: fixed;
  }

  .popup:not(.popup-active) {
    display: none;
  }

  .arrow {
    position: absolute;
    width: var(--arrow-size-div);
    height: var(--arrow-size-div);
    background: var(--arrow-color);
    z-index: 3;
    clip-path: polygon(
      var(--arrow-clipping-corner) 100%,
      var(--arrow-base-offset) calc(100% - var(--arrow-base-offset)),
      calc(var(--arrow-base-offset) - 2px) calc(100% - var(--arrow-base-offset)),
      calc(100% - var(--arrow-base-offset)) calc(var(--arrow-base-offset) - 2px),
      calc(100% - var(--arrow-base-offset)) var(--arrow-base-offset),
      100% var(--arrow-clipping-corner),
      100% 100%
    );
    rotate: 45deg;
  }

  :host([data-current-placement|='left']) .arrow {
    rotate: -45deg;
  }

  :host([data-current-placement|='right']) .arrow {
    rotate: 135deg;
  }

  :host([data-current-placement|='bottom']) .arrow {
    rotate: 225deg;
  }

  /* Hover bridge */
  .popup-hover-bridge:not(.popup-hover-bridge-visible) {
    display: none;
  }

  .popup-hover-bridge {
    position: fixed;
    z-index: 899;
    top: 0;
    right: 0;
    bottom: 0;
    left: 0;
    clip-path: polygon(
      var(--hover-bridge-top-left-x, 0) var(--hover-bridge-top-left-y, 0),
      var(--hover-bridge-top-right-x, 0) var(--hover-bridge-top-right-y, 0),
      var(--hover-bridge-bottom-right-x, 0) var(--hover-bridge-bottom-right-y, 0),
      var(--hover-bridge-bottom-left-x, 0) var(--hover-bridge-bottom-left-y, 0)
    );
  }

  /* Built-in animations */
  .show {
    animation: show var(--show-duration) ease;
  }

  .hide {
    animation: show var(--hide-duration) ease reverse;
  }

  @keyframes show {
    from {
      opacity: 0;
    }
    to {
      opacity: 1;
    }
  }

  .show-with-scale {
    animation: show-with-scale var(--show-duration) ease;
  }

  .hide-with-scale {
    animation: show-with-scale var(--hide-duration) ease reverse;
  }

  @keyframes show-with-scale {
    from {
      opacity: 0;
      scale: 0.8;
    }
    to {
      opacity: 1;
      scale: 1;
    }
  }
`});function Mh(t){return _m(t)}function fa(t){return t.assignedSlot?t.assignedSlot:t.parentNode instanceof ShadowRoot?t.parentNode.host:t.parentNode}function _m(t){for(let e=t;e;e=fa(e))if(e instanceof Element&&getComputedStyle(e).display==="none")return null;for(let e=fa(t);e;e=fa(e)){if(!(e instanceof Element))continue;let i=getComputedStyle(e);if(i.display!=="contents"&&(i.position!=="static"||Ho(i)||e.tagName==="BODY"))return e}return null}var Ph=y(()=>{_r()});function Dh(t){return t!==null&&typeof t=="object"&&"getBoundingClientRect"in t&&("contextElement"in t?t instanceof Element:!0)}var Tm,ft,In=y(()=>{zn();$n();Mt();yt();ut();ua();Ph();K();qt();Si();Tm=!!globalThis?.HTMLElement?.prototype.hasOwnProperty("popover"),ft=class extends ht{constructor(){super(...arguments),this.localize=new _t(this),this.SUPPORTS_POPOVER=!1,this.active=!1,this.placement="top",this.boundary="viewport",this.distance=0,this.skidding=0,this.arrow=!1,this.arrowPlacement="anchor",this.arrowPadding=10,this.flip=!1,this.flipFallbackPlacements="",this.flipFallbackStrategy="best-fit",this.flipPadding=0,this.shift=!1,this.shiftPadding=0,this.autoSizePadding=0,this.hoverBridge=!1,this.updateHoverBridge=()=>{if(this.hoverBridge&&this.anchorEl&&this.popup){let t=this.anchorEl.getBoundingClientRect(),e=this.popup.getBoundingClientRect(),i=this.placement.includes("top")||this.placement.includes("bottom"),o=0,n=0,r=0,s=0,a=0,l=0,h=0,d=0;i?t.top<e.top?(o=t.left,n=t.bottom,r=t.right,s=t.bottom,a=e.left,l=e.top,h=e.right,d=e.top):(o=e.left,n=e.bottom,r=e.right,s=e.bottom,a=t.left,l=t.top,h=t.right,d=t.top):t.left<e.left?(o=t.right,n=t.top,r=e.left,s=e.top,a=t.right,l=t.bottom,h=e.left,d=e.bottom):(o=e.right,n=e.top,r=t.left,s=t.top,a=e.right,l=e.bottom,h=t.left,d=t.bottom),this.style.setProperty("--hover-bridge-top-left-x",`${o}px`),this.style.setProperty("--hover-bridge-top-left-y",`${n}px`),this.style.setProperty("--hover-bridge-top-right-x",`${r}px`),this.style.setProperty("--hover-bridge-top-right-y",`${s}px`),this.style.setProperty("--hover-bridge-bottom-left-x",`${a}px`),this.style.setProperty("--hover-bridge-bottom-left-y",`${l}px`),this.style.setProperty("--hover-bridge-bottom-right-x",`${h}px`),this.style.setProperty("--hover-bridge-bottom-right-y",`${d}px`)}}}async connectedCallback(){super.connectedCallback(),await this.updateComplete,this.SUPPORTS_POPOVER=Tm,this.start()}disconnectedCallback(){super.disconnectedCallback(),this.stop()}async updated(t){super.updated(t),t.has("active")&&(this.active?this.start():this.stop()),t.has("anchor")&&this.handleAnchorChange(),this.active&&(await this.updateComplete,this.reposition())}async handleAnchorChange(){if(await this.stop(),this.anchor&&typeof this.anchor=="string"){let t=this.getRootNode();this.anchorEl=t.getElementById(this.anchor)}else this.anchor instanceof Element||Dh(this.anchor)?this.anchorEl=this.anchor:this.anchorEl=this.querySelector('[slot="anchor"]');this.anchorEl instanceof HTMLSlotElement&&(this.anchorEl=this.anchorEl.assignedElements({flatten:!0})[0]),this.anchorEl&&this.start()}start(){if(!this.anchorEl||!this.active||!this.isConnected)return;this.cleanup?.(),this.cleanup=void 0,this.popup?.showPopover?.();let t=$r(this.anchorEl,this.popup,()=>{this.reposition()});if(!this.active||!this.isConnected){t();return}this.cleanup=t}async stop(){return new Promise(t=>{this.popup?.hidePopover?.(),this.cleanup?(this.cleanup(),this.cleanup=void 0,this.removeAttribute("data-current-placement"),this.style.removeProperty("--auto-size-available-width"),this.style.removeProperty("--auto-size-available-height"),requestAnimationFrame(()=>t())):t()})}reposition(){if(!this.active||!this.anchorEl||!this.popup)return;let t=[Ir({mainAxis:this.distance,crossAxis:this.skidding})];this.sync?t.push(da({apply:({rects:o})=>{let n=this.sync==="width"||this.sync==="both",r=this.sync==="height"||this.sync==="both";this.popup.style.width=n?`${o.reference.width}px`:"",this.popup.style.height=r?`${o.reference.height}px`:""}})):(this.popup.style.width="",this.popup.style.height="");let e;this.SUPPORTS_POPOVER&&!Dh(this.anchor)&&this.boundary==="scroll"&&(e=bi(this.anchorEl).filter(o=>o instanceof Element)),this.flip&&t.push(Or({boundary:this.flipBoundary||e,fallbackPlacements:this.flipFallbackPlacements,fallbackStrategy:this.flipFallbackStrategy==="best-fit"?"bestFit":"initialPlacement",padding:this.flipPadding})),this.shift&&t.push(Rr({boundary:this.shiftBoundary||e,padding:this.shiftPadding})),this.autoSize?t.push(da({boundary:this.autoSizeBoundary||e,padding:this.autoSizePadding,apply:({availableWidth:o,availableHeight:n})=>{this.autoSize==="vertical"||this.autoSize==="both"?this.style.setProperty("--auto-size-available-height",`${n}px`):this.style.removeProperty("--auto-size-available-height"),this.autoSize==="horizontal"||this.autoSize==="both"?this.style.setProperty("--auto-size-available-width",`${o}px`):this.style.removeProperty("--auto-size-available-width")}})):(this.style.removeProperty("--auto-size-available-width"),this.style.removeProperty("--auto-size-available-height")),this.arrow&&t.push(zh({element:this.arrowEl,padding:this.arrowPadding}));let i=this.SUPPORTS_POPOVER?o=>Tn.getOffsetParent(o,Mh):Tn.getOffsetParent;Mr(this.anchorEl,this.popup,{placement:this.placement,middleware:t,strategy:this.SUPPORTS_POPOVER?"absolute":"fixed",platform:{...Tn,getOffsetParent:i}}).then(({x:o,y:n,middlewareData:r,placement:s})=>{let a=this.localize.dir()==="rtl",l={top:"bottom",right:"left",bottom:"top",left:"right"}[s.split("-")[0]];if(this.setAttribute("data-current-placement",s),Object.assign(this.popup.style,{left:`${o}px`,top:`${n}px`}),this.arrow){let h=r.arrow.x,d=r.arrow.y,p="",b="",w="",v="";if(this.arrowPlacement==="start"){let _=typeof h=="number"?`calc(${this.arrowPadding}px - var(--arrow-padding-offset))`:"";p=typeof d=="number"?`calc(${this.arrowPadding}px - var(--arrow-padding-offset))`:"",b=a?_:"",v=a?"":_}else if(this.arrowPlacement==="end"){let _=typeof h=="number"?`calc(${this.arrowPadding}px - var(--arrow-padding-offset))`:"";b=a?"":_,v=a?_:"",w=typeof d=="number"?`calc(${this.arrowPadding}px - var(--arrow-padding-offset))`:""}else this.arrowPlacement==="center"?(v=typeof h=="number"?"calc(50% - var(--arrow-size-diagonal))":"",p=typeof d=="number"?"calc(50% - var(--arrow-size-diagonal))":""):(v=typeof h=="number"?`${h}px`:"",p=typeof d=="number"?`${d}px`:"");Object.assign(this.arrowEl.style,{top:p,right:b,bottom:w,left:v,[l]:"calc(var(--arrow-base-offset) - var(--arrow-size-diagonal))"})}}),requestAnimationFrame(()=>this.updateHoverBridge()),this.dispatchEvent(new Rh)}render(){return P`
      <slot name="anchor" @slotchange=${this.handleAnchorChange}></slot>

      <span
        part="hover-bridge"
        class=${Bt({"popup-hover-bridge":!0,"popup-hover-bridge-visible":this.hoverBridge&&this.active})}
      ></span>

      <div
        popover="manual"
        part="popup"
        class=${Bt({popup:!0,"popup-active":this.active,"popup-fixed":!this.SUPPORTS_POPOVER,"popup-has-arrow":this.arrow})}
      >
        <slot></slot>
        ${this.arrow?P`<div part="arrow" class="arrow" role="presentation"></div>`:""}
      </div>
    `}};ft.css=Oh;u([j(".popup")],ft.prototype,"popup",2);u([j(".arrow")],ft.prototype,"arrowEl",2);u([f({attribute:!1,type:Boolean})],ft.prototype,"SUPPORTS_POPOVER",2);u([f()],ft.prototype,"anchor",2);u([f({type:Boolean,reflect:!0})],ft.prototype,"active",2);u([f({reflect:!0})],ft.prototype,"placement",2);u([f()],ft.prototype,"boundary",2);u([f({type:Number})],ft.prototype,"distance",2);u([f({type:Number})],ft.prototype,"skidding",2);u([f({type:Boolean})],ft.prototype,"arrow",2);u([f({attribute:"arrow-placement"})],ft.prototype,"arrowPlacement",2);u([f({attribute:"arrow-padding",type:Number})],ft.prototype,"arrowPadding",2);u([f({type:Boolean})],ft.prototype,"flip",2);u([f({attribute:"flip-fallback-placements",converter:{fromAttribute:t=>t.split(" ").map(e=>e.trim()).filter(e=>e!==""),toAttribute:t=>t.join(" ")}})],ft.prototype,"flipFallbackPlacements",2);u([f({attribute:"flip-fallback-strategy"})],ft.prototype,"flipFallbackStrategy",2);u([f({type:Object})],ft.prototype,"flipBoundary",2);u([f({attribute:"flip-padding",type:Number})],ft.prototype,"flipPadding",2);u([f({type:Boolean})],ft.prototype,"shift",2);u([f({type:Object})],ft.prototype,"shiftBoundary",2);u([f({attribute:"shift-padding",type:Number})],ft.prototype,"shiftPadding",2);u([f({attribute:"auto-size"})],ft.prototype,"autoSize",2);u([f()],ft.prototype,"sync",2);u([f({type:Object})],ft.prototype,"autoSizeBoundary",2);u([f({attribute:"auto-size-padding",type:Number})],ft.prototype,"autoSizePadding",2);u([f({attribute:"hover-bridge",type:Boolean})],ft.prototype,"hoverBridge",2);ft=u([at("wa-popup")],ft)});var Fh=y(()=>{$h();ia();oa();ma();Pr();na();ge();be();we();ve();In();zn();$n();ei();Li();le();xe();Te();Jt();fi();oi();It();Mt();ii();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var Bh=y(()=>{ma();Pr();le();xe();Jt();fi();oi();It();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var Nh,ga=y(()=>{Nh=class extends Event{constructor(t){super("wa-item-change",{bubbles:!0,cancelable:!1,composed:!0}),this.detail=t}}});var qh,ba=y(()=>{K();qh=Y`
  @layer wa-component {
    :host {
      --backdrop-color: var(--wa-color-overlay-media, color-mix(in oklab, black 90%, transparent));
      --backdrop-filter: blur(1rem);
      --media-border-radius: 0px;
      --controls-color: var(--wa-color-neutral-95);
      --controls-background: rgb(0 0 0 / 0.5);
      --show-duration: var(--wa-transition-slow);
      --hide-duration: var(--wa-transition-slow);
      --spacing: clamp(var(--wa-space-m), 3vw, var(--wa-space-2xl));
      --slide-gap: var(--wa-space-xl);
      --thumbnail-size: 3.5rem;

      display: block;
    }

    [hidden] {
      display: none !important;
    }

    .dialog {
      /* Controls only get a backing when the media can be behind them. */
      --control-fill: transparent;
      --navigation-fill: transparent;
      --control-size: 2.5rem;
      --caption-space: 0rem;
      --thumbnails-space: 0rem;

      position: fixed;
      inset: 0;
      width: 100%;
      height: 100%;
      max-width: none;
      max-height: none;
      margin: 0;
      padding: 0;
      border: none;
      background: none;
      color: var(--controls-color);
      color-scheme: dark;
      font-family: var(--wa-font-family-body);
      overflow: hidden;
      outline: none;
      overscroll-behavior: contain;

      &::backdrop {
        background: none;
      }

      /* Hides the first frame, before the lightbox has scrolled to the current slide. */
      &.preparing {
        opacity: 0;
      }

      &.zoomed {
        --control-fill: var(--controls-background);
        --navigation-fill: var(--controls-background);
      }

      /* The media is wide enough at rest to sit under the previous and next buttons. */
      &.overlapping {
        --navigation-fill: var(--controls-background);
      }

      &.has-captions {
        --caption-space: calc(3 * var(--wa-font-size-m) * var(--wa-line-height-condensed) + var(--spacing));
      }

      &.has-thumbnails {
        --thumbnails-space: calc(var(--thumbnail-size) + var(--spacing));
      }
    }

    .backdrop {
      position: absolute;
      inset: 0;
      background: var(--backdrop-color);
      backdrop-filter: var(--backdrop-filter);
    }

    /* These follow the finger during a pull, then ease back. */
    .backdrop,
    .chrome {
      transition: opacity var(--wa-transition-normal) var(--wa-transition-easing);
    }

    .pulling :is(.backdrop, .chrome) {
      transition: none;
    }

    /* Tapping an image on a touch screen hides the controls, and tapping again shows them. */
    .controls-hidden .chrome {
      opacity: 0;
      visibility: hidden;
      transition:
        opacity var(--wa-transition-normal) var(--wa-transition-easing),
        visibility 0s var(--wa-transition-normal);
    }

    /* Slides */

    .slides {
      position: absolute;
      inset: 0;
      display: flex;
      gap: var(--slide-gap);
      overflow-x: auto;
      overflow-y: hidden;
      outline: none;
      overscroll-behavior: contain;
      scroll-snap-type: x mandatory;
      scrollbar-width: none;

      /* Horizontal swipes stay native. Vertical drags and pinches are handled in script. */
      touch-action: pan-x;

      &::-webkit-scrollbar {
        display: none;
      }
    }

    .zoomed .slides {
      overflow: hidden;
      touch-action: none;
    }

    .slide {
      flex: 0 0 100%;
      display: grid;
      box-sizing: border-box;
      min-width: 0;
      padding: calc(var(--control-size) + var(--spacing) * 2) var(--spacing)
        calc(var(--spacing) + var(--caption-space) + var(--thumbnails-space));
      scroll-snap-align: center;
      scroll-snap-stop: always;

      /* Keeps zoomed media from adding to the scrollable width. */
      overflow: clip;
    }

    .frame {
      display: grid;
      place-items: center;
      min-width: 0;
      min-height: 0;
      container-type: size;
    }

    /* The largest box with the media's ratio that fits the frame, capped at its natural width. */
    .media {
      position: relative;
      width: min(100cqw, calc(100cqh * var(--ratio)), var(--natural-width));
      aspect-ratio: var(--ratio);
      border-radius: var(--media-border-radius);
      overflow: clip;
      cursor: zoom-in;

      /* Keeps the image's stacking inside the slide so the controls stay on top. */
      isolation: isolate;
      transform-origin: center;

      &:has(video, slot) {
        cursor: auto;
      }

      &.settling {
        transition: transform var(--wa-transition-slow) cubic-bezier(0.2, 0, 0, 1);
      }

      & :is(img, video) {
        display: block;
        width: 100%;
        height: 100%;
        object-fit: contain;
      }

      & video {
        background: black;
      }

      /* Images stay hidden until decoded, then fade in over the placeholder. */
      & img {
        position: relative;
        z-index: 1;
        opacity: 0;
        transition: opacity var(--wa-transition-normal) var(--wa-transition-easing);
        user-select: none;
        -webkit-user-drag: none;

        &.ready {
          opacity: 1;
        }
      }
    }

    /* Hidden while its copy animates to or from the thumbnail. Nothing fades in behind the copy. */
    .media.morphing {
      visibility: hidden;

      & :is(img, .placeholder) {
        transition: none;
      }
    }

    /* Custom content fills its slide. A single child stretches to fit. */
    ::slotted([data-lightbox-content]) {
      display: grid;
      width: 100%;
      height: 100%;
    }

    /* The thumbnail stands in for the full-size image while it loads. */
    .placeholder {
      position: absolute;
      inset: 0;
      background: center / cover no-repeat;
    }

    /* Hidden after the fade so it can't show through a transparent image. */
    img.ready ~ .placeholder {
      visibility: hidden;
      transition: visibility 0s var(--wa-transition-normal);
    }

    :host([without-zoom]) .media {
      cursor: auto;
    }

    .zoomed .media {
      cursor: zoom-out;
    }

    .panning .media {
      cursor: grabbing;
    }

    :is(.zoomed, .pulling) .media,
    .media.settling {
      will-change: transform;
    }

    /* Images that have been shown before skip the fade. */
    .media img.instant,
    img.instant ~ .placeholder {
      transition: none;
    }

    .error-message {
      position: absolute;
      inset: 0;
      z-index: 2;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: var(--wa-space-xs);
      background: var(--controls-background);
      font-size: var(--wa-font-size-s);

      & wa-icon {
        font-size: var(--wa-font-size-2xl);
      }
    }

    /* A copy of the previous image that fades out when cutting to another slide. */
    .departing {
      position: fixed;
      border-radius: var(--media-border-radius);
      object-fit: cover;
      pointer-events: none;
    }

    /* The copy of the image that animates between the thumbnail and the slide. */
    .ghost {
      position: fixed;
      inset: 0;
      pointer-events: none;

      & img {
        position: absolute;
        object-fit: cover;
        transform-origin: center;
        will-change: transform;
      }
    }

    /* Controls */

    .chrome {
      position: absolute;
      inset: 0;
      display: grid;
      grid-template-columns: auto 1fr auto;
      grid-template-rows: auto 1fr auto;
      box-sizing: border-box;
      padding: env(safe-area-inset-top, 0px) env(safe-area-inset-right, 0px) env(safe-area-inset-bottom, 0px)
        env(safe-area-inset-left, 0px);
      pointer-events: none;
    }

    .toolbar {
      grid-area: 1 / 1 / 2 / -1;
      display: flex;
      align-items: center;
      gap: var(--wa-space-xs);
      padding: var(--spacing);
    }

    .counter {
      padding: var(--wa-space-2xs) var(--wa-space-s);
      border-radius: var(--wa-border-radius-pill);
      background: var(--control-fill);
      font-size: var(--wa-font-size-s);
      transition: background var(--wa-transition-fast) var(--wa-transition-easing);
      font-variant-numeric: tabular-nums;
      unicode-bidi: isolate;
    }

    .spacer {
      flex: 1 1 auto;
    }

    .control,
    .caption,
    .thumbnails,
    ::slotted([slot='actions']) {
      pointer-events: auto;
    }

    /* Slotted actions match the built-in controls. Buttons read these tokens, and page styles can override them. */
    ::slotted([slot='actions']) {
      --wa-form-control-height: var(--control-size);
      --wa-form-control-border-radius: var(--wa-border-radius-pill);
      --wa-form-control-padding-inline: 0.875em;
      --wa-color-fill-loud: var(--control-fill);
      --wa-color-fill-normal: var(--control-fill);
      --wa-color-fill-quiet: var(--control-fill);
      --wa-color-border-loud: transparent;
      --wa-color-border-normal: transparent;
      --wa-color-border-quiet: transparent;
      --wa-color-on-loud: var(--controls-color);
      --wa-color-on-normal: var(--controls-color);
      --wa-color-on-quiet: var(--controls-color);
      --wa-color-mix-hover: var(--controls-color) 20%;
      --wa-color-mix-active: var(--controls-color) 30%;
      --wa-focus-ring: solid 2px var(--controls-color);
      --wa-focus-ring-offset: 2px;
    }

    /* Native buttons and links have no tokens to read, so they're styled directly. */
    ::slotted(:is(button, a)[slot='actions']) {
      display: inline-grid;
      place-items: center;
      box-sizing: border-box;
      min-width: var(--control-size);
      height: var(--control-size);
      margin: 0;
      padding: 0 0.75em;
      border: solid 1px transparent;
      border-radius: var(--wa-border-radius-pill);
      background: var(--control-fill);
      color: var(--controls-color);
      font: inherit;
      text-decoration: none;
      cursor: pointer;
    }

    .control {
      flex: 0 0 auto;
      display: grid;
      place-items: center;
      width: var(--control-size);
      height: var(--control-size);
      margin: 0;
      padding: 0;
      border: solid 1px transparent;
      border-radius: var(--wa-border-radius-circle);
      background: var(--control-fill);
      color: inherit;
      font: inherit;
      cursor: pointer;
      transition: background var(--wa-transition-fast) var(--wa-transition-easing);
      -webkit-tap-highlight-color: transparent;

      /* The hover tint goes over the backing, so the icon keeps its contrast with the media behind it. */
      @media (hover: hover) {
        &:not([aria-disabled='true']):hover {
          background: color-mix(in oklab, var(--controls-color) 20%, var(--control-fill));
        }
      }

      &[aria-disabled='true'] {
        opacity: 0.5;
        cursor: default;
      }
    }

    /* A two-tone ring stays visible over light and dark images. */
    :is(.control, .thumbnail):focus-visible,
    ::slotted(:is(button, a)[slot='actions']:focus-visible) {
      outline: solid 2px var(--controls-color);
      outline-offset: 2px;
      box-shadow: 0 0 0 4px black;
    }

    @media (pointer: coarse) {
      /* A comfortable touch target. */
      .dialog {
        --control-size: 2.75rem;
      }

      /* Swiping, pinching, and double tapping replace these on touch screens. */
      .zoom,
      .navigation {
        display: none;
      }
    }

    /* On short screens, like a phone on its side, the controls overlay the media. */
    @media (max-height: 30rem) {
      .dialog {
        --control-fill: var(--controls-background);
        --navigation-fill: var(--controls-background);
      }

      .slide {
        padding-block: var(--spacing) calc(var(--spacing) + var(--thumbnails-space));
      }

      .caption {
        padding: var(--wa-space-2xs) var(--wa-space-s);
        border-radius: var(--wa-border-radius-m);
        background: var(--controls-background);
      }
    }

    @media (forced-colors: active) {
      .backdrop {
        background: Canvas;
      }
    }

    .navigation {
      align-self: center;
      margin-inline: var(--spacing);
      background: var(--navigation-fill);

      @media (hover: hover) {
        &:not([aria-disabled='true']):hover {
          background: color-mix(in oklab, var(--controls-color) 20%, var(--navigation-fill));
        }
      }

      &.previous {
        grid-area: 2 / 1;
      }

      &.next {
        grid-area: 2 / 3;
      }
    }

    .footer {
      grid-area: 3 / 1 / 4 / -1;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: var(--spacing);
      min-width: 0;
      padding: var(--spacing);
    }

    /* Longer captions are cut to the three lines reserved for them, so the media never resizes between slides. */
    .caption {
      display: -webkit-box;
      max-width: 70ch;
      overflow: hidden;
      font-size: var(--wa-font-size-m);
      line-height: var(--wa-line-height-condensed);
      text-align: center;
      text-wrap: balance;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 3;
    }

    /* Hidden while zoomed, where they would be unreadable over the image. */
    .caption,
    .thumbnails {
      transition:
        opacity var(--wa-transition-normal) var(--wa-transition-easing),
        visibility 0s;
    }

    .zoomed :is(.caption, .thumbnails) {
      opacity: 0;
      visibility: hidden;
      transition:
        opacity var(--wa-transition-normal) var(--wa-transition-easing),
        visibility 0s var(--wa-transition-normal);
    }

    .thumbnails {
      position: relative;
      display: flex;
      gap: var(--wa-space-xs);
      max-width: 100%;
      padding: 4px;
      overflow-x: auto;
      scrollbar-width: none;

      &::-webkit-scrollbar {
        display: none;
      }
    }

    .thumbnail {
      flex: 0 0 auto;
      width: var(--thumbnail-size);
      height: var(--thumbnail-size);
      margin: 0;
      padding: 0;
      border: none;
      border-radius: var(--wa-border-radius-s);
      background: black;
      overflow: hidden;
      cursor: pointer;

      /* Centers the strip without clipping it when it overflows. */
      &:first-child {
        margin-inline-start: auto;
      }

      &:last-child {
        margin-inline-end: auto;
      }

      & img {
        display: block;
        width: 100%;
        height: 100%;
        object-fit: cover;
        opacity: 0.5;
        transition: opacity var(--wa-transition-fast) var(--wa-transition-easing);
      }

      @media (hover: hover) {
        &:hover img {
          opacity: 0.8;
        }
      }

      &[aria-selected='true'] {
        outline: solid 2px var(--controls-color);
        outline-offset: 1px;

        & img {
          opacity: 1;
        }
      }
    }

    /* The selected thumbnail already has a ring, so focus needs its own. */
    .thumbnail:focus-visible {
      outline: solid 3px var(--wa-color-focus);
      outline-offset: 2px;
      box-shadow: none;
    }

    @media (prefers-reduced-motion: reduce) {
      .media.settling,
      .media img,
      .caption,
      .thumbnails,
      .backdrop,
      .chrome {
        transition: none;
      }
    }
  }
`});var Uh,wa=y(()=>{K();Uh=Y`
  .wa-visually-hidden:not(:focus-within),
  .wa-visually-hidden-force,
  .wa-visually-hidden-hint::part(hint),
  .wa-visually-hidden-label::part(label),
  .wa-visually-hidden-label::part(form-control-label) {
    top: 0px !important;
    left: 0px !important;
    position: absolute !important;
    width: 1px !important;
    height: 1px !important;
    clip: rect(0 0 0 0) !important;
    clip-path: inset(50%) !important;
    border: none !important;
    overflow: hidden !important;
    white-space: nowrap !important;
    padding: 0 !important;
  }
`});var Hh,zm,Wo,Wh=y(()=>{ti();fn();Hh="important",zm=" !"+Hh,Wo=qi(class extends mi{constructor(t){if(super(t),t.type!==_e.ATTRIBUTE||t.name!=="style"||t.strings?.length>2)throw Error("The `styleMap` directive must be used in the `style` attribute and must be the only part in the attribute.")}render(t){return Object.keys(t).reduce((e,i)=>{let o=t[i];return o==null?e:e+`${i=i.includes("-")?i:i.replace(/(?:^(webkit|moz|ms|o)|)(?=[A-Z])/g,"-$&").toLowerCase()}:${o};`},"")}update(t,[e]){let{style:i}=t.element;if(this.ft===void 0)return this.ft=new Set(Object.keys(e)),this.render(e);for(let o of this.ft)e[o]==null&&(this.ft.delete(o),o.includes("-")?i.removeProperty(o):i[o]=null);for(let o in e){let n=e[o];if(n!=null){this.ft.add(o);let r=typeof n=="string"&&n.endsWith(zm);o.includes("-")||r?i.setProperty(o,r?n.slice(0,-11):n,r?Hh:""):i[o]=n}}return Yt}})});var va=y(()=>{Wh()});var ya,Vh,jh,Yh,xa,Dr,ka,Tt,Xh=y(()=>{ga();ba();ao();pn();ge();be();we();ve();wa();ei();Li();Jt();It();Mt();yt();ut();K();qt();Si();ho();va();ya="cubic-bezier(0.2, 0, 0, 1)",Vh=10,jh=300,Yh=2.5,xa=120,Dr=50,ka=()=>new Promise(t=>requestAnimationFrame(()=>t())),Tt=class extends ht{constructor(){super(),this.localize=new _t(this),this.originalTrigger=null,this.announcer=null,this.announceFrame=0,this.isClosing=!1,this.morphId=0,this.morphAnimations=[],this.isReady=!1,this.hasRunSync=!1,this.hasSyncedItems=!1,this.lastItem=null,this.lastIndex=-1,this.pitch=0,this.stageWidth=0,this.scrollFrame=0,this.indexFromScroll=!1,this.isJump=!1,this.requestedDirection=0,this.departing=null,this.isProgrammaticScroll=!1,this.scrollOrigin=0,this.visibleFrom=0,this.visibleTo=0,this.naturalSizes=new WeakMap,this.failedItems=new WeakSet,this.loadedItems=new WeakSet,this.contentContainers=new Map,this.contentSlots=new WeakMap,this.contentCount=0,this.scale=1,this.x=0,this.y=0,this.activeMedia=null,this.fitRect=null,this.stageRect=null,this.transformFrame=0,this.overlapFrame=0,this.gesture=null,this.pointer=null,this.pinch={distance:0,scale:1,x:0,y:0},this.gestureScale=1,this.didDrag=!1,this.downOnMedia=!1,this.lastTap={time:0,x:0,y:0},this.tapTimeout=0,this.itemList=[],this.hasOpened=!1,this.isZoomed=!1,this.open=!1,this.index=0,this.label="",this.loop=!1,this.withThumbnails=!1,this.withoutNavigation=!1,this.withoutCounter=!1,this.withoutZoom=!1,this.handleWheel=t=>{if(this.isProgrammaticScroll=!1,!this.canZoom)return;let e=t.deltaMode===WheelEvent.DOM_DELTA_LINE?16:1;if(t.ctrlKey){if(t.preventDefault(),this.measure()){let i=si(this.scale*Math.exp(-t.deltaY*e*.01),1,this.maxZoom);this.zoomAt(t.clientX,t.clientY,i)}}else this.isZoomed&&(t.preventDefault(),this.panBy(-t.deltaX*e,-t.deltaY*e))},this.handleTouchStart=t=>{t.touches.length!==2||this.gesture==="pull"||!this.canZoom||this.isClosing||!this.measure()||(t.cancelable&&t.preventDefault(),this.gesture="pinch",this.didDrag=!0,this.dialog.classList.remove("pulling"),this.pinch={...this.getPinch(t),scale:this.scale})},this.handleTouchMove=t=>{if(this.gesture==="pull"){t.cancelable&&t.preventDefault();return}if(this.gesture!=="pinch"||t.touches.length<2)return;t.cancelable&&t.preventDefault();let{distance:e,x:i,y:o}=this.getPinch(t),n=si(this.pinch.scale*e/this.pinch.distance,.75,this.maxZoom),r=n/this.scale,s=this.fitRect,a=s.left+s.width/2+this.x,l=s.top+s.height/2+this.y;this.setTransform(n,this.x-(this.pinch.x-a)*(r-1)+(i-this.pinch.x),this.y-(this.pinch.y-l)*(r-1)+(o-this.pinch.y),{free:n<1}),this.pinch.x=i,this.pinch.y=o},this.handleTouchEnd=t=>{this.gesture==="pinch"&&t.touches.length<2&&(this.gesture=null,this.pointer=null,this.settle())},this.handleGestureStart=t=>{this.gesture==="pinch"||!this.canZoom||!this.measure()||(t.preventDefault(),this.gestureScale=this.scale)},this.handleGestureChange=t=>{if(this.gesture==="pinch"||!this.canZoom||!this.fitRect)return;t.preventDefault();let{scale:e,clientX:i,clientY:o}=t;this.zoomAt(i,o,si(this.gestureScale*e,1,this.maxZoom))},this.handleDocumentKeyDown=t=>{t.key==="Escape"&&this.open&&Be(this)&&(t.preventDefault(),t.stopPropagation(),this.requestClose(this.dialog))},this.handleHostClick=t=>{let e=t.target,i=e.closest?.('[data-lightbox="close"]');if(i&&this.open){this.requestClose(i);return}let o=e.closest?.("wa-lightbox-item"),n=o?this.itemList.indexOf(o):-1,r=t.button===0&&!t.metaKey&&!t.ctrlKey&&!t.shiftKey&&!t.altKey;n>-1&&r&&!t.defaultPrevented&&(t.preventDefault(),this.index=n,this.open=!0)},this.addEventListener("click",this.handleHostClick)}get items(){return[...this.itemList]}get currentItem(){return this.itemList[this.currentIndex]}get currentIndex(){return si(Math.round(this.index)||0,0,Math.max(0,this.itemList.length-1))}get currentMedia(){return this.shadowRoot?.querySelector(`.slide[data-index="${this.currentIndex}"] .media`)??null}get canZoom(){let t=this.currentItem;return!this.withoutZoom&&!!t&&t.type!=="video"&&!t.contentTemplate&&!this.failedItems.has(t)}get maxZoom(){let t=this.currentItem,e=t&&(t.width||this.naturalSizes.get(t)?.width)||0;return Math.max(2,e&&this.fitRect?e/this.fitRect.width:3)}connectedCallback(){super.connectedCallback(),!!1&&this.updateComplete.then(()=>{this.isConnected&&(this.mutationObserver?.disconnect(),this.syncItems(),this.mutationObserver=new MutationObserver(t=>{let e=i=>i!==this.announcer&&i.closest?.("wa-lightbox")===this&&!i.closest?.("[data-lightbox-content]");t.some(i=>e(i.target))&&this.syncItems()}),this.mutationObserver.observe(this,{childList:!0,subtree:!0}))})}disconnectedCallback(){super.disconnectedCallback(),this.mutationObserver?.disconnect(),cancelAnimationFrame(this.announceFrame),so(this),this.removeOpenListeners(),this.dialog?.open&&(this.dialog.close(),this.open=!1,this.isReady=!1,this.isClosing=!1,this.customStates.set("open",!1),this.resetMorph(),this.syncActiveItem())}firstUpdated(t){super.firstUpdated(t),this.slides.addEventListener("wheel",this.handleWheel,{passive:!1}),this.slides.addEventListener("touchstart",this.handleTouchStart,{passive:!1}),this.slides.addEventListener("touchmove",this.handleTouchMove,{passive:!1}),this.slides.addEventListener("touchend",this.handleTouchEnd),this.slides.addEventListener("touchcancel",this.handleTouchEnd),this.slides.addEventListener("gesturestart",this.handleGestureStart,{passive:!1}),this.slides.addEventListener("gesturechange",this.handleGestureChange,{passive:!1}),new ResizeObserver(()=>this.handleResize()).observe(this.slides),this.open&&(this.addOpenListeners(),ro(this),this.dialog.showModal(),this.customStates.set("open",!0),this.updateComplete.then(async()=>{await ka(),this.isReady=!0,this.scrollToIndex(this.currentIndex),this.syncActiveItem(),this.announce(),this.scrollThumbnailIntoView()}))}willUpdate(t){if(super.willUpdate(t),this.open&&(this.hasOpened=!0),t.has("index")&&this.hasUpdated){let i=Math.abs(this.currentIndex-this.lastIndex)===1,o=this.isReady&&!this.indexFromScroll&&(this.isJump||!i)&&!Ee();this.departing=o?this.getDepartingImage():null}let e=t.has("index")||t.has("itemList");this.hasUpdated&&e&&this.resetZoom()}updated(t){super.updated(t),this.syncContent();let e=t.has("itemList");if(!t.has("index")&&!e)return;let i=this.currentIndex,o=this.currentItem??null,n=this.dialog.open&&this.isReady,r=i!==this.lastIndex||o!==this.lastItem;if(n&&r&&!this.indexFromScroll){this.ghost.hidden||this.morphAnimations.forEach(l=>l.finish());let a=o!==this.lastItem&&Math.abs(i-this.lastIndex)===1&&!this.isJump&&!Ee();this.scrollToIndex(i,a?"smooth":"instant"),!a&&o!==this.lastItem&&!Ee()&&this.crossfade(this.requestedDirection||Math.sign(i-this.lastIndex)||1)}if(this.indexFromScroll=!1,this.isJump=!1,this.requestedDirection=0,this.departing=null,o!==this.lastItem){let s=this.lastItem,a=this.lastIndex;this.lastItem=o,this.lastIndex=i,this.pauseVideos(s),this.syncActiveItem(),this.hasSyncedItems&&o&&this.dispatchEvent(new Nh({index:i,previousIndex:a,item:o,previousItem:s})),n&&o&&(this.updateOverlap(),this.announce(),this.scrollThumbnailIntoView(),o.customStates.has("empty")||o.scrollIntoView({block:"nearest",inline:"nearest"}))}else this.lastIndex=i;e&&this.hasSyncedItems&&this.dialog.open&&this.itemList.length===0&&this.requestClose(this.dialog),e&&this.hasRunSync&&(this.hasSyncedItems=!0)}syncItems(){this.hasRunSync=!0;let t=this.currentItem,e=[...this.querySelectorAll("wa-lightbox-item")].filter(n=>n.closest("wa-lightbox")===this&&!n.closest("[data-lightbox-content]"));if(!(e.length!==this.itemList.length||e.some((n,r)=>n!==this.itemList[r]))){this.requestUpdate();return}this.itemList=e;let o=t?e.indexOf(t):-1;o>-1&&o!==this.index?this.index=o:t&&o===-1&&(this.index=this.currentIndex)}syncActiveItem(){let t=this.currentItem;for(let e of this.itemList)e.customStates.set("active",this.open&&e===t)}pauseVideos(t){this.shadowRoot?.querySelectorAll("video").forEach(e=>e.pause());for(let[e,i]of this.contentContainers)for(let o of i.querySelectorAll("*"))typeof o.pause=="function"?o.pause():"playing"in o?o.playing=!1:o instanceof HTMLIFrameElement&&(t===void 0||t===e)&&(o.src=o.src)}getContentSlot(t){return this.contentSlots.has(t)||this.contentSlots.set(t,`content-${++this.contentCount}`),this.contentSlots.get(t)}syncContent(){if(!this.hasOpened)return;let t=this.currentIndex;this.itemList.forEach((e,i)=>{let o=e.contentTemplate;if(!o||Math.abs(i-t)>1||this.contentContainers.has(e))return;let n=document.createElement("div");n.slot=this.getContentSlot(e),n.setAttribute("data-lightbox-content",""),n.append(o.content.cloneNode(!0)),this.append(n),this.contentContainers.set(e,n)});for(let[e,i]of this.contentContainers)(!this.itemList.includes(e)||!e.contentTemplate)&&(i.remove(),this.contentContainers.delete(e))}addOpenListeners(){document.addEventListener("keydown",this.handleDocumentKeyDown),pi(this)}removeOpenListeners(){document.removeEventListener("keydown",this.handleDocumentKeyDown),ye(this)}getDuration(t){return Ee()?0:lc(getComputedStyle(this).getPropertyValue(t))}handleOpenChange(){this.open&&!this.dialog.open?this.show():!this.open&&this.dialog.open&&(this.open=!0,this.requestClose(this.dialog))}async show(){let t=new Me;if(this.dispatchEvent(t),t.defaultPrevented){this.open=!1;return}if(this.originalTrigger=document.activeElement,this.open=!0,this.addOpenListeners(),this.dialog.classList.add("preparing"),ro(this),this.dialog.showModal(),this.customStates.set("open",!0),this.syncActiveItem(),await this.updateComplete,await ka(),!this.dialog.open||this.isClosing)return;this.isReady=!0,this.pitch=0,this.updateOverlap(),this.scrollToIndex(this.currentIndex),this.dialog.focus({preventScroll:!0}),this.announce(),this.scrollThumbnailIntoView();let e=this.getDuration("--show-duration"),i=this.currentItem,o=this.currentMedia,n=i?this.getVisibleThumbnail(i):null,r=s=>Ni(s,[{opacity:0},{opacity:1}],{duration:e,easing:"ease"});if(i&&o&&n&&e>0){let s=await this.morph("open",i,o,n,e,()=>{this.dialog.classList.remove("preparing"),r(this.backdrop),r(this.chrome)});s?s():this.isClosing||(this.dialog.classList.remove("preparing"),await r(this.dialog))}else this.dialog.classList.remove("preparing"),await r(this.dialog);this.isClosing||!this.dialog.open||this.dispatchEvent(new Fe)}async requestClose(t){if(this.isClosing)return;let e=new Pe({source:t});if(this.dispatchEvent(e),e.defaultPrevented){this.open=!0,this.settle();return}this.isClosing=!0,this.isReady=!1,this.morphId++,this.departingImage.hidden=!0,this.removeOpenListeners(),this.pauseVideos();let i=this.dialog.classList.contains("preparing")?0:this.getDuration("--hide-duration"),o=this.currentItem,n=this.currentMedia,r=o?this.getVisibleThumbnail(o):null,s={duration:i,easing:"ease",fill:"forwards"},a=!1;if(o&&n&&r&&i>0){let h=[];a=!!await this.morph("close",o,n,r,i,()=>{h=[this.backdrop,this.chrome].map(p=>Ni(p,[{opacity:getComputedStyle(p).opacity},{opacity:0}],s))}),await Promise.all(h)}a||await Ni(this.dialog,[{opacity:getComputedStyle(this.dialog).opacity},{opacity:0}],s),this.open=!1,this.dialog.close(),so(this),this.customStates.set("open",!1),this.resetMorph();for(let h of[this.dialog,this.backdrop,this.chrome])h.getAnimations().forEach(d=>d.cancel()),h.style.opacity="";clearTimeout(this.tapTimeout),this.dialog.classList.remove("pulling","panning","preparing","overlapping","controls-hidden"),this.resetZoom(),this.syncActiveItem(),this.isClosing=!1;let l=o&&!o.customStates.has("empty")?o:this.originalTrigger;typeof l?.focus=="function"&&l.focus({preventScroll:!0}),this.dispatchEvent(new De)}getVisibleThumbnail(t){let e=t.thumbnailElement,i=e?.getBoundingClientRect();return i&&e.complete&&e.naturalWidth>0&&i.width>0&&i.height>0&&i.bottom>0&&i.right>0&&i.top<window.innerHeight&&i.left<window.innerWidth?e:null}async morph(t,e,i,o,n,r){let s=++this.morphId,a=!this.ghost.hidden,l=a?this.ghostImage.getBoundingClientRect():i.getBoundingClientRect(),h=a?getComputedStyle(this.ghost).clipPath:"none",d=o.getBoundingClientRect(),p=getComputedStyle(o),b=parseFloat(p.borderTopLeftRadius)||0,w=(parseFloat(getComputedStyle(i).borderTopLeftRadius)||0)*(l.width/(i.offsetWidth||1)),v=window.innerWidth,_=window.innerHeight,m=i.querySelector("img"),C=m?.classList.contains("ready")?m.currentSrc:e.thumbnailSrc,T=l.width/l.height,E=d.width/d.height>T,S=(p.objectFit==="contain"?!E:E)?d.width:d.height*T,k=S/T,z=B=>B.left+B.width/2,M=B=>B.top+B.height/2,I=`translate(${z(d)-z(l)}px, ${M(d)-M(l)}px) scale(${S/l.width})`,R="translate(0px, 0px) scale(1)",N=b>0||w>0||Math.abs(S-d.width)>1||Math.abs(k-d.height)>1,G=(B,Ge)=>`inset(${B.top}px ${v-B.right}px ${_-B.bottom}px ${B.left}px round ${Ge}px)`,W=G(d,b),F=h!=="none"?h:G(l,w);this.morphAnimations.forEach(B=>B.cancel());let ot=this.ghostImage;if(ot.src=C,Object.assign(ot.style,{left:`${l.left}px`,top:`${l.top}px`,width:`${l.width}px`,height:`${l.height}px`}),!a&&(await Promise.race([ot.decode().catch(()=>{}),new Promise(B=>setTimeout(B,100))]),s!==this.morphId||!ot.complete||!ot.naturalWidth))return null;this.ghost.hidden=!1,i.classList.add("morphing"),this.setMorphingItem(e),r?.();let mt=t==="open",H={duration:n,easing:ya,fill:"both"},J=[ot.animate([{transform:mt?I:R},{transform:mt?R:I}],H)];if((N||h!=="none")&&J.push(this.ghost.animate([{clipPath:mt?W:F},{clipPath:mt?F:W}],H)),this.morphAnimations=J,!a){if(J.forEach(B=>B.pause()),await ka(),s!==this.morphId)return J.forEach(B=>B.cancel()),()=>{};J.forEach(B=>B.playState==="paused"&&B.play())}return await Promise.allSettled(J.map(B=>B.finished)),()=>{s===this.morphId&&this.resetMorph()}}getDepartingImage(){let t=this.shadowRoot?.querySelector(`.slide[data-index="${this.lastIndex}"] .media`),e=t?.querySelector("img"),i=e?.classList.contains("ready")?e.currentSrc:this.lastItem?.thumbnailSrc;return t&&i?{src:i,rect:t.getBoundingClientRect()}:null}crossfade(t){let e=this.getDuration("--wa-transition-slow"),i=t*(this.localize.dir()==="rtl"?-1:1)*this.slides.clientWidth,o=this.departingImage;if(o.getAnimations().forEach(s=>s.cancel()),Ni(this.slides,[{translate:`${i*.05}px 0`,opacity:0},{opacity:1,offset:.4},{translate:"0 0",opacity:1}],{duration:e,easing:ya}),!this.departing)return;let{src:n,rect:r}=this.departing;o.src=n,Object.assign(o.style,{left:`${r.left}px`,top:`${r.top}px`,width:`${r.width}px`,height:`${r.height}px`}),o.hidden=!1,Ni(o,[{translate:"0 0",opacity:1},{translate:`${i*-.025}px 0`,opacity:0}],{duration:e,easing:ya}).then(()=>{o.getAnimations().length===0&&(o.hidden=!0)})}resetMorph(){this.morphAnimations.forEach(t=>t.cancel()),this.morphAnimations=[],this.ghost&&(this.ghost.hidden=!0),this.departingImage&&(this.departingImage.hidden=!0),this.shadowRoot?.querySelectorAll(".media.morphing").forEach(t=>t.classList.remove("morphing")),this.setMorphingItem(null)}setMorphingItem(t){for(let e of this.itemList)e.customStates.set("morphing",e===t)}getPitch(){return this.pitch||(this.pitch=this.slides.clientWidth+(parseFloat(getComputedStyle(this.slides).columnGap)||0)),this.pitch}getScrollLeft(t){return t*this.getPitch()*(this.localize.dir()==="rtl"?-1:1)}scrollToIndex(t,e="instant"){let i=this.getScrollLeft(t);this.scrollOrigin=this.slides.scrollLeft,this.isProgrammaticScroll=e==="smooth"&&Math.abs(i-this.scrollOrigin)>1,this.slides.scrollTo({left:i,behavior:e})}handleScroll(){let t=Math.abs(this.slides.scrollLeft)/this.getPitch();if(this.visibleFrom=Math.floor(t),this.visibleTo=Math.ceil(t),this.isZoomed){let e=this.getScrollLeft(this.currentIndex);Math.abs(this.slides.scrollLeft-e)>.5&&this.slides.scrollTo({left:e,behavior:"instant"});return}this.scrollFrame||this.isProgrammaticScroll||(this.scrollFrame=requestAnimationFrame(()=>{if(this.scrollFrame=0,!this.dialog.open||this.isProgrammaticScroll||this.itemList.length===0||this.slides.clientWidth!==this.stageWidth)return;let e=si(Math.round(Math.abs(this.slides.scrollLeft)/this.getPitch()),0,this.itemList.length-1);e!==this.currentIndex&&(this.indexFromScroll=!0,this.index=e)}))}handleScrollEnd(){this.isProgrammaticScroll&&Math.abs(this.slides.scrollLeft-this.scrollOrigin)<2||(this.isProgrammaticScroll=!1,this.handleScroll(),this.requestUpdate())}handleResize(){this.updateOverlap(),this.stageWidth=this.slides.clientWidth,this.pitch=0,this.resetZoom(),this.dialog.open&&this.scrollToIndex(this.currentIndex)}scrollThumbnailIntoView(){let t=this.thumbnails,e=t?.querySelector('[aria-selected="true"]');e&&t.scrollTo({left:e.offsetLeft-(t.clientWidth-e.offsetWidth)/2,behavior:Ee()?"instant":"smooth"})}updateOverlap(){cancelAnimationFrame(this.overlapFrame),this.overlapFrame=requestAnimationFrame(()=>{let t=this.currentMedia,e=this.shadowRoot?.querySelector(".navigation:not([hidden])");if(!t||!e||!this.dialog.open)return;let i=(this.slides.clientWidth-t.offsetWidth)/2,o=e.offsetWidth+parseFloat(getComputedStyle(e).marginInlineStart)*2;this.dialog.classList.toggle("overlapping",i<o)})}measure(){let t=this.currentMedia;return t?((this.activeMedia!==t||!this.fitRect)&&(this.scrollToIndex(this.currentIndex),this.activeMedia=t,this.fitRect=t.getBoundingClientRect(),this.stageRect=this.slides.getBoundingClientRect()),!0):!1}setTransform(t,e,i,o={}){let n=this.activeMedia,r=this.fitRect,s=this.stageRect;if(!n||!r||!s)return;if(!o.free){let l=r.width*t,h=r.height*t,d=r.left+r.width/2,p=r.top+r.height/2;e=l<=s.width?0:si(e,s.right-d-l/2,s.left-d+l/2),i=h<=s.height?0:si(i,s.bottom-p-h/2,s.top-p+h/2)}let a=this.scale>1;if(this.scale=t,this.x=e,this.y=i,n.classList.toggle("settling",!!o.animate),cancelAnimationFrame(this.transformFrame),this.transformFrame=requestAnimationFrame(()=>{n.style.transform=t===1&&e===0&&i===0?"":`translate3d(${e}px, ${i}px, 0) scale(${t})`}),this.isZoomed=t>1,this.customStates.set("zoomed",this.isZoomed),this.isZoomed&&!a){let l=this.currentItem,h=n.querySelector("img");h&&l?.srcset&&!l.sizes&&(h.sizes=`${Math.ceil(r.width*this.maxZoom)}px`)}}zoomAt(t,e,i,o=!1){if(!this.canZoom||!this.measure())return;let n=this.fitRect,r=i/this.scale,s=n.left+n.width/2+this.x,a=n.top+n.height/2+this.y;this.setTransform(i,this.x-(t-s)*(r-1),this.y-(e-a)*(r-1),{animate:o})}zoomAtCenter(t){if(!this.canZoom||!this.measure())return;let e=this.stageRect;this.zoomAt(e.left+e.width/2,e.top+e.height/2,si(t,1,this.maxZoom),!Ee())}panBy(t,e,i=!1){this.setTransform(this.scale,this.x+t,this.y+e,{animate:i})}settle(){this.backdrop.style.opacity="",this.chrome.style.opacity="",this.setMorphingItem(null),this.activeMedia&&this.fitRect&&this.setTransform(si(this.scale,1,this.maxZoom),this.x,this.y,{animate:!Ee()})}resetZoom(){cancelAnimationFrame(this.transformFrame),this.activeMedia&&(this.activeMedia.classList.remove("settling"),this.activeMedia.style.transform=""),this.scale=1,this.x=0,this.y=0,this.activeMedia=null,this.fitRect=null,this.gesture=null,this.isZoomed=!1,this.customStates.set("zoomed",!1)}handlePointerDown(t){this.isProgrammaticScroll=!1,!(!t.isPrimary||t.button!==0)&&(this.didDrag=!1,this.downOnMedia=t.composedPath().some(e=>e instanceof Element&&e.classList.contains("media")),this.pointer={id:t.pointerId,startX:t.clientX,startY:t.clientY,lastX:t.clientX,lastY:t.clientY,lastTime:t.timeStamp,velocityY:0},this.isZoomed&&this.gesture!=="pinch"&&(this.gesture="pan",this.slides.setPointerCapture(t.pointerId)))}handlePointerMove(t){let e=this.pointer;if(!e||t.pointerId!==e.id||this.gesture==="pinch")return;let i=t.clientX-e.startX,o=t.clientY-e.startY;if(Math.hypot(i,o)>Vh&&(this.didDrag=!0),this.gesture==="pan")this.dialog.classList.toggle("panning",this.didDrag),this.panBy(t.clientX-e.lastX,t.clientY-e.lastY);else if(this.gesture==="pull")this.pull(i,o);else if(t.pointerType!=="mouse"&&!this.isZoomed&&!this.isClosing&&Math.abs(o)>Vh&&Math.abs(o)>Math.abs(i)*1.5&&this.measure()){this.gesture="pull",this.dialog.classList.add("pulling"),this.slides.setPointerCapture(t.pointerId),e.startX=t.clientX,e.startY=t.clientY;let r=this.currentItem;r&&this.getVisibleThumbnail(r)&&this.setMorphingItem(r)}let n=t.timeStamp-e.lastTime;n>0&&(e.velocityY=.7*((t.clientY-e.lastY)/n)+.3*e.velocityY),e.lastX=t.clientX,e.lastY=t.clientY,e.lastTime=t.timeStamp}handlePointerUp(t){let e=this.pointer;if(!e||t.pointerId!==e.id)return;let i=this.gesture;if(this.pointer=null,this.dialog.classList.remove("panning"),i==="pinch")return;if(this.gesture=null,i==="pull"){let n=t.clientY-e.startY,r=Math.abs(n),s=e.velocityY*Math.sign(n);this.dialog.classList.remove("pulling"),r>xa||r>xa/4&&s>.4?this.requestClose(this.dialog):this.settle();return}if(this.didDrag||!this.downOnMedia)return;let o=t.timeStamp-this.lastTap.time<jh&&Math.hypot(t.clientX-this.lastTap.x,t.clientY-this.lastTap.y)<30;if(t.pointerType==="mouse"||o){if(this.lastTap.time=0,clearTimeout(this.tapTimeout),this.canZoom&&this.measure()){let n=this.scale>1?1:Math.min(this.maxZoom,Yh);this.zoomAt(t.clientX,t.clientY,n,!Ee())}}else{this.lastTap={time:t.timeStamp,x:t.clientX,y:t.clientY};let n=this.currentItem;n&&n.type!=="video"&&!n.contentTemplate&&(clearTimeout(this.tapTimeout),this.tapTimeout=window.setTimeout(()=>this.dialog.classList.toggle("controls-hidden"),this.canZoom?jh:0))}}handlePointerCancel(t){t.pointerId===this.pointer?.id&&(this.pointer=null,this.dialog.classList.remove("panning"),this.gesture!=="pinch"&&(this.gesture==="pull"&&(this.dialog.classList.remove("pulling"),this.settle()),this.gesture=null))}pull(t,e){let i=si(Math.abs(e)/(xa*2.5),0,1);this.setTransform(1-i*.25,t,e,{free:!0}),this.backdrop.style.opacity=String(1-i*.7),this.chrome.style.opacity=String(1-Math.min(1,i*3))}handleZoomClick(){this.zoomAtCenter(this.isZoomed?1:Yh)}handleThumbnailClick(t){this.isJump=!0,this.index=t}handleSlidesClick(){!this.isReady||!this.ghost.hidden||this.dialog.classList.contains("preparing")||!this.didDrag&&!this.downOnMedia&&this.requestClose(this.dialog)}getPinch(t){let[e,i]=[t.touches[0],t.touches[1]];return{distance:Math.hypot(e.clientX-i.clientX,e.clientY-i.clientY),x:(e.clientX+i.clientX)/2,y:(e.clientY+i.clientY)/2}}handleDialogCancel(t){t.preventDefault(),t.target===this.dialog&&Be(this)&&this.requestClose(this.dialog)}handleKeyDown(t){if(this.dialog.classList.remove("controls-hidden"),t.ctrlKey||t.metaKey||t.altKey||t.composedPath().some(n=>n instanceof HTMLElement&&(n.isContentEditable||n.hasAttribute("data-lightbox-content")||["input","textarea","select","video"].includes(n.localName))))return;let i=this.localize.dir()==="rtl",o=!!this.shadowRoot?.activeElement?.closest(".thumbnails");switch(t.key){case"ArrowLeft":case"ArrowRight":{let n=t.key==="ArrowLeft";this.isZoomed?this.panBy(n?Dr:-Dr,0,!Ee()):n===i?this.next():this.previous();break}case"ArrowUp":case"ArrowDown":if(!this.isZoomed)return;this.panBy(0,t.key==="ArrowUp"?Dr:-Dr,!Ee());break;case"Home":this.index=0;break;case"End":this.index=this.itemList.length-1;break;case"+":case"=":this.zoomIn();break;case"-":case"_":this.zoomOut();break;case"0":this.zoomAtCenter(1);break;default:return}t.preventDefault(),o&&this.updateComplete.then(()=>{this.thumbnails.querySelector('[aria-selected="true"]')?.focus({preventScroll:!0})})}announce(){let t=this.currentItem;if(!t)return;this.announcer||(this.announcer=document.createElement("div"),this.announcer.slot="announcer",this.announcer.setAttribute("aria-live","polite"),this.append(this.announcer));let e=this.itemList.length,o=[e>1?this.localize.term("compactPageXOfY",this.currentIndex+1,e):"",t.resolvedAlt,t.caption].filter(Boolean),n=[...new Set(o)].join(", "),r=this.announcer;r.textContent="",cancelAnimationFrame(this.announceFrame),this.announceFrame=requestAnimationFrame(()=>{this.announceFrame=requestAnimationFrame(()=>{r.textContent=n})})}next(){let t=this.itemList.length-1;this.currentIndex<t?this.index=this.currentIndex+1:this.loop&&t>0&&(this.requestedDirection=1,this.index=0)}previous(){let t=this.itemList.length-1;this.currentIndex>0?this.index=this.currentIndex-1:this.loop&&t>0&&(this.requestedDirection=-1,this.index=t)}zoomIn(){this.zoomAtCenter(this.scale*2)}zoomOut(){this.zoomAtCenter(this.scale/2)}async handleImageLoad(t,e){await e.decode().catch(()=>{}),this.loadedItems.has(t)&&e.classList.add("instant"),this.loadedItems.add(t),e.classList.add("ready"),this.handleMediaLoad(t,e.naturalWidth,e.naturalHeight)}handleMediaLoad(t,e,i){let o=this.naturalSizes.get(t),n=this.failedItems.delete(t);this.naturalSizes.set(t,{width:e,height:i}),(n||o?.width!==e||o?.height!==i)&&(this.scale===1&&(this.fitRect=null),this.requestUpdate(),this.updateComplete.then(()=>this.updateOverlap()))}handleMediaError(t){this.failedItems.add(t),this.requestUpdate()}renderSlide(t,e,i,o){let n=Math.abs(e-i)<=1||e>=this.visibleFrom&&e<=this.visibleTo,r=this.localize.term("compactPageXOfY",e+1,o);return P`
      <div
        part="slide"
        id="slide-${e}"
        class="slide"
        data-index=${e}
        role="group"
        aria-label=${r}
        ?inert=${e!==i}
      >
        ${n?this.renderMedia(t,e,i):""}
      </div>
    `}renderMedia(t,e,i){let o=!!t.contentTemplate,n=this.naturalSizes.get(t),r=t.thumbnailElement,s=t.width||n?.width||0,a=t.height||n?.height||0,l=s&&a?s/a:r?.naturalWidth&&r.naturalHeight?r.naturalWidth/r.naturalHeight:t.type==="video"||o?16/9:1.5,h=this.failedItems.has(t),d=t.thumbnailSrc,p=t.resolvedAlt;return P`
      <div class="frame">
        <div
          class="media"
          style=${Wo({"--ratio":String(l),"--natural-width":s?`${s}px`:"100cqw"})}
        >
          ${o?P`<slot name=${this.getContentSlot(t)}></slot>`:t.type==="video"?P`
                  <video
                    part="video"
                    src=${lt(t.src||void 0)}
                    poster=${lt(d||void 0)}
                    aria-label=${lt(p||void 0)}
                    controls
                    playsinline
                    preload="metadata"
                    @loadedmetadata=${b=>{let w=b.target;this.handleMediaLoad(t,w.videoWidth,w.videoHeight)}}
                    @error=${()=>this.handleMediaError(t)}
                  ></video>
                `:P`
                  <img
                    part="image"
                    src=${lt(t.src||void 0)}
                    srcset=${lt(t.srcset||void 0)}
                    sizes=${lt(t.sizes||(t.srcset?"100vw":void 0))}
                    alt=${p}
                    decoding="async"
                    draggable="false"
                    fetchpriority=${e===i?"high":"low"}
                    @load=${b=>this.handleImageLoad(t,b.target)}
                    @error=${()=>this.handleMediaError(t)}
                  />
                  ${d?P`
                        <div
                          class="placeholder"
                          style=${Wo({backgroundImage:`url("${d.replace(/"/g,"%22")}")`})}
                        ></div>
                      `:""}
                `}
          ${h?P`
                <div class="error-message">
                  <wa-icon library="system" name="image"></wa-icon>
                  ${this.localize.term("mediaLoadError")}
                </div>
              `:""}
        </div>
      </div>
    `}render(){let t=this.itemList,e=t.length,i=this.currentIndex,o=t[i],n=this.localize.dir()==="rtl",r=e>1,s=this.withThumbnails&&r,a=this.canZoom;return P`
      <slot></slot>

      <dialog
        part="dialog"
        class=${Bt({dialog:!0,zoomed:this.isZoomed,"has-captions":t.some(l=>l.caption),"has-thumbnails":s})}
        aria-label=${this.label||this.localize.term("lightbox")}
        tabindex="-1"
        @cancel=${this.handleDialogCancel}
        @keydown=${this.handleKeyDown}
      >
        <div part="backdrop" class="backdrop"></div>

        <div
          part="scroll-container"
          class="slides"
          tabindex="-1"
          @scroll=${this.handleScroll}
          @scrollend=${this.handleScrollEnd}
          @click=${this.handleSlidesClick}
          @pointerdown=${this.handlePointerDown}
          @pointermove=${this.handlePointerMove}
          @pointerup=${this.handlePointerUp}
          @pointercancel=${this.handlePointerCancel}
          @dragstart=${l=>l.preventDefault()}
        >
          ${this.hasOpened?t.map((l,h)=>this.renderSlide(l,h,i,e)):""}
        </div>

        <img class="departing" alt="" draggable="false" hidden />
        <div class="ghost" hidden><img alt="" draggable="false" /></div>

        <div class="chrome">
          <div part="toolbar" class="toolbar">
            <span part="counter" class="counter" ?hidden=${!r||this.withoutCounter}>
              ${this.localize.term("compactPageXOfY",i+1,e)}
            </span>
            <span class="spacer"></span>
            <slot name="actions"></slot>
            <button
              part="zoom-button"
              class="control zoom"
              type="button"
              ?hidden=${!a}
              aria-label=${this.localize.term(this.isZoomed?"zoomOut":"zoomIn")}
              @click=${this.handleZoomClick}
            >
              <slot name="zoom-in-icon" ?hidden=${this.isZoomed}>
                <wa-icon library="system" name="magnifying-glass-plus"></wa-icon>
              </slot>
              <slot name="zoom-out-icon" ?hidden=${!this.isZoomed}>
                <wa-icon library="system" name="magnifying-glass-minus"></wa-icon>
              </slot>
            </button>
            <button
              part="close-button"
              class="control"
              type="button"
              aria-label=${this.localize.term("close")}
              @click=${l=>this.requestClose(l.currentTarget)}
            >
              <slot name="close-icon"><wa-icon library="system" name="xmark"></wa-icon></slot>
            </button>
          </div>

          <button
            part="navigation-button navigation-button-previous"
            class="control navigation previous"
            type="button"
            ?hidden=${!r||this.withoutNavigation}
            aria-label=${this.localize.term("previousSlide")}
            aria-disabled=${!this.loop&&i===0?"true":"false"}
            @click=${this.previous}
          >
            <slot name="previous-icon">
              <wa-icon library="system" name=${n?"chevron-right":"chevron-left"}></wa-icon>
            </slot>
          </button>

          <button
            part="navigation-button navigation-button-next"
            class="control navigation next"
            type="button"
            ?hidden=${!r||this.withoutNavigation}
            aria-label=${this.localize.term("nextSlide")}
            aria-disabled=${!this.loop&&i===e-1?"true":"false"}
            @click=${this.next}
          >
            <slot name="next-icon">
              <wa-icon library="system" name=${n?"chevron-left":"chevron-right"}></wa-icon>
            </slot>
          </button>

          <div class="footer">
            <div part="caption" class="caption" ?hidden=${!o?.caption}>${o?.caption||wt}</div>

            <div part="thumbnails" class="thumbnails" role="tablist" ?hidden=${!s}>
              ${s?t.map((l,h)=>{let d=h===i,p=l.thumbnailSrc;return P`
                      <button
                        part="thumbnail ${d?"thumbnail-active":""}"
                        class="thumbnail"
                        type="button"
                        role="tab"
                        aria-selected=${d?"true":"false"}
                        aria-controls="slide-${h}"
                        aria-label=${this.localize.term("goToSlide",h+1,e)}
                        tabindex=${d?"0":"-1"}
                        @click=${()=>this.handleThumbnailClick(h)}
                      >
                        ${p?P`<img src=${p} alt="" draggable="false" loading="lazy" />`:""}
                      </button>
                    `}):""}
            </div>
          </div>
        </div>

        <div class="wa-visually-hidden"><slot name="announcer"></slot></div>
      </dialog>
    `}};Tt.css=[Uh,qh];u([j(".dialog")],Tt.prototype,"dialog",2);u([j(".backdrop")],Tt.prototype,"backdrop",2);u([j(".slides")],Tt.prototype,"slides",2);u([j(".chrome")],Tt.prototype,"chrome",2);u([j(".ghost")],Tt.prototype,"ghost",2);u([j(".ghost img")],Tt.prototype,"ghostImage",2);u([j(".departing")],Tt.prototype,"departingImage",2);u([j(".thumbnails")],Tt.prototype,"thumbnails",2);u([Et()],Tt.prototype,"itemList",2);u([Et()],Tt.prototype,"hasOpened",2);u([Et()],Tt.prototype,"isZoomed",2);u([f({type:Boolean,reflect:!0})],Tt.prototype,"open",2);u([f({type:Number,reflect:!0})],Tt.prototype,"index",2);u([f({reflect:!0})],Tt.prototype,"label",2);u([f({type:Boolean,reflect:!0})],Tt.prototype,"loop",2);u([f({attribute:"with-thumbnails",type:Boolean,reflect:!0})],Tt.prototype,"withThumbnails",2);u([f({attribute:"without-navigation",type:Boolean,reflect:!0})],Tt.prototype,"withoutNavigation",2);u([f({attribute:"without-counter",type:Boolean,reflect:!0})],Tt.prototype,"withoutCounter",2);u([f({attribute:"without-zoom",type:Boolean,reflect:!0})],Tt.prototype,"withoutZoom",2);u([st("open",{waitUntilFirstUpdate:!0})],Tt.prototype,"handleOpenChange",1);Tt=u([at("wa-lightbox")],Tt);document.addEventListener("click",t=>{let e=t.target.closest?.("[data-lightbox]");if(!(e instanceof Element))return;let[i,o,n]=cr(e.getAttribute("data-lightbox")||"");if(i!=="open"||!o?.length)return;let s=e.getRootNode().getElementById(o);if(s?.localName!=="wa-lightbox"){console.warn(`A lightbox with an ID of "${o}" could not be found in this document.`);return}let a=0;n&&(a=s.items.findIndex(l=>l.id===n),a===-1&&(console.warn(`A lightbox item with an ID of "${n}" could not be found in this lightbox.`,s),a=0)),s.index=a,s.open=!0})});var Kh,Fr=y(()=>{K();Kh=Y`
  @layer wa-component {
    :host {
      display: block;
    }

    /* Items with nothing slotted are data only. */
    :host(:state(empty)) {
      display: none;
    }

    .trigger {
      position: relative;
      display: block;
      border-radius: inherit;
      color: inherit;
      text-decoration: none;
      cursor: zoom-in;
    }

    .trigger:focus-visible {
      outline: none;
    }

    /* The ring goes on the thumbnail so it follows the thumbnail's own corners. */
    .trigger:focus-visible ::slotted(*) {
      outline: var(--wa-focus-ring);
      outline-offset: var(--wa-focus-ring-offset);
    }

    ::slotted(img) {
      display: block;
    }

    [hidden] {
      display: none !important;
    }

    /* Marks a thumbnail as a video. It matches the controls in the lightbox. */
    .play-button {
      position: absolute;
      inset: 0;
      display: grid;
      place-items: center;
      width: 3rem;
      height: 3rem;
      margin: auto;
      border-radius: var(--wa-border-radius-circle);
      background: var(--controls-background, rgb(0 0 0 / 0.5));
      color: var(--controls-color, white);
      font-size: var(--wa-font-size-l);
      pointer-events: none;
      transition: background var(--wa-transition-fast) var(--wa-transition-easing);
    }

    @media (hover: hover) {
      .trigger:hover .play-button {
        background: color-mix(in oklab, var(--controls-color, white) 20%, var(--controls-background, rgb(0 0 0 / 0.5)));
      }
    }

    /* The lightbox hides the thumbnail while its image animates to or from the slide. */
    :host(:state(morphing)) :is(::slotted(*), .play-button) {
      visibility: hidden;
    }
  }
`});var oe,Ca=y(()=>{Fr();yt();ut();K();qt();ho();oe=class extends ht{constructor(){super(...arguments),this.hasOnlyDecorativeImage=!1,this.type="image",this.src="",this.srcset="",this.sizes="",this.alt="",this.caption="",this.thumbnail=""}firstUpdated(t){super.firstUpdated(t),this.handleSlotChange()}updated(t){super.updated(t),this.closest("wa-lightbox")?.requestUpdate?.()}get thumbnailElement(){return this.querySelector("img")}get thumbnailSrc(){let t=this.thumbnailElement;return t?.currentSrc||t?.src||this.thumbnail}get contentTemplate(){return this.querySelector(":scope > template")}get resolvedAlt(){return this.alt||this.thumbnailElement?.alt||""}focus(t){this.trigger?.focus(t)}handleSlotChange(){let t=this.defaultSlot.assignedNodes({flatten:!0}).some(e=>e.nodeType===Node.ELEMENT_NODE?e.localName!=="template":!!e.textContent?.trim());this.customStates.set("empty",!t),this.hasOnlyDecorativeImage=this.thumbnailElement?.alt===""&&!this.textContent?.trim()}handleKeyDown(t){!this.src&&(t.key==="Enter"||t.key===" ")&&(t.preventDefault(),this.trigger.click())}render(){let t=this.hasOnlyDecorativeImage&&this.alt?this.alt:void 0;return P`
      <a
        part="trigger"
        class="trigger"
        href=${lt(this.src||void 0)}
        role=${lt(this.src?void 0:"button")}
        tabindex=${lt(this.src?void 0:"0")}
        aria-haspopup="dialog"
        aria-label=${lt(t)}
        @keydown=${this.handleKeyDown}
      >
        <slot @slotchange=${this.handleSlotChange}></slot>
        <span part="play-button" class="play-button" ?hidden=${this.type!=="video"}>
          <slot name="play-icon"><wa-icon library="system" name="play"></wa-icon></slot>
        </span>
      </a>
    `}};oe.css=Kh;u([j(".trigger")],oe.prototype,"trigger",2);u([j("slot")],oe.prototype,"defaultSlot",2);u([Et()],oe.prototype,"hasOnlyDecorativeImage",2);u([f({reflect:!0})],oe.prototype,"type",2);u([f()],oe.prototype,"src",2);u([f()],oe.prototype,"srcset",2);u([f()],oe.prototype,"sizes",2);u([f()],oe.prototype,"alt",2);u([f()],oe.prototype,"caption",2);u([f()],oe.prototype,"thumbnail",2);u([f({type:Number})],oe.prototype,"width",2);u([f({type:Number})],oe.prototype,"height",2);oe=u([at("wa-lightbox-item")],oe)});var Zh=y(()=>{K();(()=>{if(!1)return;let t=(o,n)=>{let r=0;return function(...s){window.clearTimeout(r),r=window.setTimeout(()=>{o.call(this,...s)},n)}},e=(o,n,r)=>{let s=o[n];o[n]=function(...a){s.call(this,...a),r.call(this,s,...a)}};if(!("onscrollend"in window)){let o=new Set,n=new WeakMap,r=a=>{o.add(a.pointerId)},s=a=>{o.delete(a.pointerId)};document.addEventListener("pointerdown",r),document.addEventListener("pointerup",s),e(EventTarget.prototype,"addEventListener",function(a,l){if(l!=="scroll")return;let h=t(()=>{o.size?h():this.dispatchEvent(new Event("scrollend"))},100);a.call(this,"scroll",h,{passive:!0}),n.set(this,h)}),e(EventTarget.prototype,"removeEventListener",function(a,l){if(l!=="scroll")return;let h=n.get(this);h&&a.call(this,"scroll",h,{passive:!0})})}})()});var Gh=y(()=>{Xh();ga();ba();Ca();Fr();ao();pn();ge();be();we();ve();wa();ei();Zh();Li();Jt();fi();oi();It();Mt();ii();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var Qh=y(()=>{Ca();Fr();fi();oi();It();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var Jh,Br=y(()=>{K();Jh=Y`
  :host {
    --current-text-color: var(--wa-color-brand-on-loud);

    display: block;
    color: var(--wa-color-text-normal);
    -webkit-user-select: none;
    user-select: none;

    position: relative;
    display: flex;
    align-items: center;
    font: inherit;
    padding: 0.5em 1em 0.5em 0.25em;
    border-radius: var(--wa-border-radius-s);
    line-height: var(--wa-line-height-condensed);
    transition: var(--wa-transition-fast) background-color var(--wa-transition-easing);
    cursor: pointer;
  }

  :host(:focus) {
    outline: none;
  }

  @media (hover: hover) {
    :host(:not(:state(disabled), :state(current)):is(:state(hover), :hover)) {
      background-color: var(--wa-color-neutral-fill-normal);
      color: var(--wa-color-neutral-on-normal);
    }
  }

  :host(:state(current)),
  :host(:state(disabled):state(current)) {
    background-color: var(--wa-form-control-activated-color);
    color: var(--current-text-color);
    opacity: 1;
  }

  :host(:state(disabled)) {
    outline: none;
    opacity: 0.5;
    cursor: not-allowed;
  }

  .label {
    flex: 1 1 auto;
    display: inline-block;
  }

  .check {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: var(--wa-font-size-smaller);
    visibility: hidden;
    width: 2em;
  }

  :host(:state(selected)) .check {
    visibility: visible;
  }

  .start,
  .end {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
  }

  .start::slotted(*) {
    margin-inline-end: 0.5em;
  }

  .end::slotted(*) {
    margin-inline-start: 0.5em;
  }

  @media (forced-colors: active) {
    :host(:hover:not([aria-disabled='true'])) {
      outline: dashed 1px SelectedItem;
      outline-offset: -1px;
    }
  }
`});function Rn(t,e=0){if(!t||!globalThis.Node)return"";if(typeof t[Symbol.iterator]=="function")return(Array.isArray(t)?t:[...t]).map(n=>Rn(n,--e)).join("");let i=t;if(i.nodeType===Node.TEXT_NODE)return i.textContent??"";if(i.nodeType===Node.ELEMENT_NODE){let o=i;if(o.hasAttribute("slot")||o.matches("style, script"))return"";if(o instanceof HTMLSlotElement){let n=o.assignedNodes({flatten:!0});if(n.length>0)return Rn(n,--e)}return e>-1?Rn(o,--e):o.textContent??""}return i.hasChildNodes()?Rn(i.childNodes,--e):""}var ci,Sa=y(()=>{Br();Mt();yt();ut();K();qt();ci=class extends ht{constructor(){super(...arguments),this.localize=new _t(this),this.cachedDefaultLabel="",this.isInitialized=!1,this.isDefaultLabelDirty=!0,this.current=!1,this.value="",this.disabled=!1,this.selected=!1,this.defaultSelected=!1,this._label="",this.handleHover=t=>{t.type==="mouseenter"?this.customStates.set("hover",!0):t.type==="mouseleave"&&this.customStates.set("hover",!1)}}set label(t){let e=this._label;this._label=t||"",this._label!==e&&this.requestUpdate("label",e)}get label(){return this._label?this._label:this.defaultLabel}get defaultLabel(){return(this.isDefaultLabelDirty||!this.cachedDefaultLabel)&&this.updateDefaultLabel(),this.cachedDefaultLabel}connectedCallback(){super.connectedCallback(),this.setAttribute("role","option"),this.setAttribute("aria-selected","false"),this.addEventListener("mouseenter",this.handleHover),this.addEventListener("mouseleave",this.handleHover)}disconnectedCallback(){super.disconnectedCallback(),this.removeEventListener("mouseenter",this.handleHover),this.removeEventListener("mouseleave",this.handleHover)}handleDefaultSlotChange(){if(this.isDefaultLabelDirty=!0,!this.isInitialized){this.isInitialized=!0;return}let t=this.closest("wa-select, wa-combobox");t&&customElements.whenDefined(t.localName).then(()=>t.handleDefaultSlotChange?.())}willUpdate(t){t.has("defaultSelected")&&(this.didSSR&&this.hasUpdated||!this.didSSR)&&this.syncDefaultSelected(),super.willUpdate(t)}syncDefaultSelected(){if("closest"in this&&!this.closest("wa-combobox, wa-select")?.hasInteracted&&this.defaultSelected){let t=this.selected;this.selected=this.defaultSelected,this.requestUpdate("selected",t)}}updated(t){t.has("disabled")&&(this.setAttribute("aria-disabled",this.disabled?"true":"false"),this.customStates.set("disabled",this.disabled)),t.has("selected")&&(this.setAttribute("aria-selected",this.selected?"true":"false"),this.customStates.set("selected",this.selected)),t.has("value")&&(typeof this.value!="string"&&(this.value=String(this.value)),this.handleDefaultSlotChange()),t.has("current")&&this.customStates.set("current",this.current),super.updated(t)}async firstUpdated(t){if(super.firstUpdated(t),this.didSSR&&!this.hasUpdated?(await this.updateComplete,this.syncDefaultSelected()):this.syncDefaultSelected(),this.selected&&!this.defaultSelected){let e=this.closest("wa-select, wa-combobox");e&&!e.hasInteracted&&(await customElements.whenDefined(e?.localName),await e.updateComplete,e.selectionChanged?.())}}updateDefaultLabel(){let t=this.cachedDefaultLabel;this.cachedDefaultLabel=Rn(this).trim(),this.isDefaultLabelDirty=!1;let e=this.cachedDefaultLabel!==t;return!this._label&&e&&this.requestUpdate("label",t),e}render(){let t=this.selected;return this.didSSR&&!this.hasUpdated?(this.updateComplete.then(()=>{this.requestUpdate()}),wt):P`
      ${t?P`<wa-icon
            part="checked-icon"
            class="check"
            name="check"
            library="system"
            variant="solid"
            aria-hidden="true"
          ></wa-icon>`:P`<span part="checked-icon" class="check" aria-hidden="true"></span>`}
      <slot part="start" name="start" class="start"></slot>
      <slot part="label" class="label" @slotchange=${this.handleDefaultSlotChange}></slot>
      <slot part="end" name="end" class="end"></slot>
    `}};ci.css=Jh;u([j(".label")],ci.prototype,"defaultSlot",2);u([Et()],ci.prototype,"current",2);u([f({reflect:!0})],ci.prototype,"value",2);u([f({type:Boolean})],ci.prototype,"disabled",2);u([f({type:Boolean,attribute:!1})],ci.prototype,"selected",2);u([f({type:Boolean,attribute:"selected"})],ci.prototype,"defaultSelected",2);u([f()],ci.prototype,"label",1);ci=u([at("wa-option")],ci)});var td=y(()=>{Sa();Br();fi();oi();It();Mt();ii();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var ed,La=y(()=>{K();ed=Y`
  :host {
    --tag-max-size: 10ch;
    --show-duration: var(--wa-transition-fast);
    --hide-duration: var(--wa-transition-fast);
  }

  /* Add ellipses to multi select options */
  :host wa-tag::part(content) {
    display: initial;
    white-space: nowrap;
    text-overflow: ellipsis;
    overflow: hidden;
    max-width: var(--tag-max-size);
  }

  :host .disabled [part~='combobox'] {
    opacity: 0.5;
    cursor: not-allowed;
    outline: none;
  }

  :host .enabled:is(.open, :focus-within) [part~='combobox'] {
    outline-color: var(--wa-color-focus);
  }

  /** The popup */
  .select {
    flex: 1 1 auto;
    display: inline-flex;
    width: 100%;
    position: relative;
    vertical-align: middle;

    /* Pass through from select to the popup */
    --show-duration: inherit;
    --hide-duration: inherit;

    &::part(popup) {
      z-index: 900;
    }

    &[data-current-placement^='top']::part(popup) {
      transform-origin: bottom;
    }

    &[data-current-placement^='bottom']::part(popup) {
      transform-origin: top;
    }
  }

  /* Combobox */
  .combobox {
    flex: 1;
    display: flex;
    width: 100%;
    min-width: 0;
    align-items: center;
    justify-content: start;

    min-height: var(--wa-form-control-height);

    background-color: var(--wa-form-control-background-color);
    border-color: var(--wa-form-control-border-color);
    border-radius: var(--wa-form-control-border-radius);
    border-style: var(--wa-form-control-border-style);
    border-width: var(--wa-form-control-border-width);
    color: var(--wa-form-control-value-color);
    cursor: pointer;
    font-family: inherit;
    font-weight: var(--wa-form-control-value-font-weight);
    line-height: var(--wa-form-control-value-line-height);
    overflow: hidden;
    padding: 0 var(--wa-form-control-padding-inline);
    position: relative;
    vertical-align: middle;
    transition:
      background-color var(--wa-transition-normal),
      border-color var(--wa-transition-normal),
      outline-color var(--wa-transition-fast);
    transition-timing-function: var(--wa-transition-easing);
    outline: var(--wa-focus-ring-style) var(--wa-focus-ring-width) transparent;
    outline-offset: var(--wa-focus-ring-offset);

    /* Pills */
    :host([pill]) & {
      border-radius: var(--wa-border-radius-pill);
    }
  }

  /* Appearance modifiers */
  :host([appearance='outlined']) .combobox {
    background-color: var(--wa-form-control-background-color);
    border-color: var(--wa-form-control-border-color);
  }

  :host([appearance='filled']) .combobox {
    background-color: var(--wa-color-neutral-fill-quiet);
    border-color: var(--wa-color-neutral-fill-quiet);
  }

  :host([appearance='filled-outlined']) .combobox {
    background-color: var(--wa-color-neutral-fill-quiet);
    border-color: var(--wa-form-control-border-color);
  }

  .display-input {
    position: relative;
    width: 100%;
    font: inherit;
    border: none;
    background: none;
    line-height: var(--wa-form-control-value-line-height);
    color: var(--wa-form-control-value-color);
    /* The input is readonly, so Chrome would otherwise draw a text caret while it has focus. */
    caret-color: transparent;
    cursor: inherit;
    overflow: hidden;
    padding: 0;
    margin: 0;
    -webkit-appearance: none;

    &:focus {
      outline: none;
    }

    &::placeholder {
      color: var(--wa-form-control-placeholder-color);
    }
  }

  /*
   * Tags can be any content, so check for a non-empty container rather than wa-tag. has-selection forces a restyle
   * when the selection changes, since WebKit doesn't re-evaluate :has(:not(:empty)) when tags are cleared.
   */
  .select.multiple.has-selection {
    --_padding-with-tags: calc(var(--wa-form-control-height) * 0.1 - var(--wa-form-control-border-width));

    & .combobox:has(.tags:not(:empty)) {
      padding-block: var(--_padding-with-tags);
      padding-inline-start: var(--_padding-with-tags);
    }
  }

  /* Visually hide the display input when multiple is enabled */
  .select.multiple.has-selection .combobox:has(.tags:not(:empty)) .display-input {
    position: absolute;
    z-index: -1;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    opacity: 0;
  }

  .value-input {
    position: absolute;
    z-index: -1;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    opacity: 0;
    padding: 0;
    margin: 0;
  }

  .tags {
    display: flex;
    flex: 1;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.25em;

    /* Nested inside the box, so a step down from the box's radius */
    & wa-tag:not([pill]) {
      border-radius: var(--wa-border-radius-s);
    }

    .disabled & {
      cursor: not-allowed !important;
    }
  }

  /* Start and End */

  .start,
  .end {
    flex: 0;
    display: inline-flex;
    align-items: center;
    color: var(--wa-color-neutral-on-quiet);
  }

  .end::slotted(*) {
    margin-inline-start: var(--wa-form-control-padding-inline);
  }

  .start::slotted(*) {
    margin-inline-end: var(--wa-form-control-padding-inline);
  }

  .select.multiple.has-selection .combobox:has(.tags:not(:empty)) .start::slotted(*) {
    margin-inline-start: calc(var(--wa-form-control-padding-inline) - var(--_padding-with-tags));
  }

  /* Clear button */
  [part~='clear-button'] {
    flex: 0 0 auto;
    display: inline-flex;
    align-self: stretch;
    align-items: center;
    justify-content: center;
    inline-size: 1.5em;
    font-size: inherit;
    color: var(--wa-color-neutral-on-quiet);
    border: none;
    background: none;
    padding: 0;
    transition: color var(--wa-transition-normal);
    cursor: pointer;
    /* The box is wider than the glyph, so overhang half that growth on each side. Keeps the glyph
       on the same trailing axis as the segmented-field pickers' clear buttons. */
    margin-inline-start: calc(var(--wa-form-control-padding-inline) - 0.125em);
    margin-inline-end: -0.125em;

    &:focus {
      outline: none;
    }

    @media (hover: hover) {
      &:hover {
        color: color-mix(in oklab, currentColor, var(--wa-color-mix-hover));
      }
    }

    &:active {
      color: color-mix(in oklab, currentColor, var(--wa-color-mix-active));
    }
  }

  /* Expand icon */
  .expand-icon {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    color: var(--wa-color-neutral-on-quiet);
    transition: rotate var(--wa-transition-slow) var(--wa-transition-easing);
    rotate: 0deg;
    margin-inline-start: var(--wa-form-control-padding-inline);

    .open & {
      rotate: -180deg;
    }
  }

  /* Listbox */
  .listbox {
    display: block;
    position: relative;
    font: inherit;
    box-shadow: var(--wa-shadow-m);
    background: var(--wa-color-surface-raised);
    border-color: var(--wa-color-surface-border);
    border-radius: var(--wa-border-radius-m);
    border-style: var(--wa-border-style);
    border-width: var(--wa-border-width-s);
    padding: 0.25em;
    overflow: auto;
    overscroll-behavior: none;

    /* Make sure it adheres to the popup's auto size */
    max-width: var(--auto-size-available-width);
    max-height: var(--auto-size-available-height);

    &::slotted(wa-divider) {
      --spacing: 0.5em;
    }
  }

  /* Space options with half the listbox's padding */
  .listbox slot:not([name]) {
    display: flex;
    flex-direction: column;
    gap: 0.125em;
  }

  slot:not([name])::slotted(small) {
    display: block;
    font-size: var(--wa-font-size-smaller);
    font-weight: var(--wa-font-weight-semibold);
    color: var(--wa-color-text-quiet);
    padding-block: 0.5em;
    padding-inline: 2.25em;
  }
`});var id,Aa=y(()=>{id=class extends Event{constructor(){super("wa-clear",{bubbles:!0,cancelable:!1,composed:!0})}}});var od,Ea=y(()=>{od=(t={})=>{let{validationElement:e,validationProperty:i}=t;e||typeof document<"u"&&"createElement"in document&&(e=Object.assign(document.createElement("input"),{required:!0})),i||(i="value");let o={observedAttributes:["required"],message:e?.validationMessage,checkValidity(n){let r={message:"",isValid:!0,invalidKeys:[]};return(n.required??n.hasAttribute("required"))&&!n[i]&&(r.message=typeof o.message=="function"?o.message(n):o.message||"",r.isValid=!1,r.invalidKeys.push("valueMissing")),r}};return o}});var Nr,On=y(()=>{K();Nr=Y`
  :host {
    display: flex;
    flex-direction: column;
  }

  /* Treat wrapped labels, inputs, and hints as direct children of the host element */
  [part~='form-control'] {
    display: contents;
  }

  /* Label */
  :is([part~='form-control-label'], [part~='label']):has(*:not(:empty)),
  :is([part~='form-control-label'], [part~='label']).has-label {
    display: inline-flex;
    color: var(--wa-form-control-label-color);
    font-weight: var(--wa-form-control-label-font-weight);
    line-height: var(--wa-form-control-label-line-height);
    margin-block-end: 0.5em;
  }

  :host([required]) :is([part~='form-control-label'], [part~='label'])::after {
    content: var(--wa-form-control-required-content);
    margin-inline-start: var(--wa-form-control-required-content-offset);
    color: var(--wa-form-control-required-content-color);
  }

  /* Help text */
  [part~='hint'] {
    display: block;
    color: var(--wa-form-control-hint-color);
    font-weight: var(--wa-form-control-hint-font-weight);
    line-height: var(--wa-form-control-hint-line-height);
    margin-block-start: 0.5em;
    font-size: var(--wa-font-size-smaller);

    &:not(.has-slotted, .has-hint, .has-count) {
      display: none;
    }
  }
`});var Mn,nd,rd=y(()=>{ti();fn();Mn=class extends mi{constructor(e){if(super(e),this.it=wt,e.type!==_e.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(e){if(e===wt||e==null)return this._t=void 0,this.it=e;if(e===Yt)return e;if(typeof e!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(e===this.it)return this._t;this.it=e;let i=[e];return i.raw=i,this._t={_$litType$:this.constructor.resultType,strings:i,values:[]}}};Mn.directiveName="unsafeHTML",Mn.resultType=1;nd=qi(Mn)});var sd=y(()=>{rd()});var et,ad=y(()=>{La();ao();ge();be();we();ve();Aa();ei();Ea();On();uo();le();xe();Te();Jt();It();Mt();ut();K();qt();Si();sd();et=class extends ae{constructor(){super(...arguments),this.assumeInteractionOn=["blur","input"],this.cachedOptions=null,this.hasSlotController=new Ne(this,"hint","label"),this.localize=new _t(this),this.selectionOrder=new Map,this.typeToSelectString="",this.slotChangePending=!1,this.openTransition={open:!1},this.displayLabel="",this.selectedOptions=[],this.name="",this._defaultValue=null,this.size="m",this.placeholder="",this.multiple=!1,this.maxOptionsVisible=3,this.disabled=!1,this.withClear=!1,this.open=!1,this.appearance="outlined",this.pill=!1,this.label="",this.placement="bottom",this.hint="",this.withLabel=!1,this.withHint=!1,this.required=!1,this.getTag=t=>P`
        <wa-tag
          part="tag"
          exportparts="
            content:tag__content,
            remove-button:tag__remove-button,
            remove-button__base:tag__remove-button__base,
            remove-button__button:tag__remove-button__button
          "
          ?pill=${this.pill}
          size=${this.size}
          with-remove
          data-value=${t.value}
          @wa-remove=${e=>this.handleTagRemove(e,t)}
        >
          ${t.label}
        </wa-tag>
      `,this.handleDocumentFocusIn=t=>{let e=t.composedPath();this&&!e.includes(this)&&this.hide()},this.handleDocumentKeyDown=t=>{let e=t.target,i=e.closest('[part~="clear-button"]')!==null,o=e.closest("wa-button")!==null;if(!this.disabled&&!(i||o)){if(t.key==="Escape"&&this.open&&Be(this)&&(t.preventDefault(),t.stopPropagation(),this.hide(),this.displayInput.focus({preventScroll:!0})),t.key==="Enter"||t.key===" "&&this.typeToSelectString===""){if(t.preventDefault(),t.stopImmediatePropagation(),!this.open){this.show();return}this.currentOption&&!this.currentOption.disabled&&(this.valueHasChanged=!0,this.hasInteracted=!0,this.multiple?this.toggleOptionSelection(this.currentOption):this.setSelectedOptions(this.currentOption),this.updateComplete.then(()=>{this.dispatchEvent(new InputEvent("input",{bubbles:!0,composed:!0})),this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0}))}),this.multiple||(this.hide(),this.displayInput.focus({preventScroll:!0})));return}if(["ArrowUp","ArrowDown","Home","End"].includes(t.key)){let n=this.getAllOptions(),r=n.indexOf(this.currentOption),s=Math.max(0,r);if(t.preventDefault(),!this.open&&(this.show(),this.currentOption))return;t.key==="ArrowDown"?(s=r+1,s>n.length-1&&(s=0)):t.key==="ArrowUp"?(s=r-1,s<0&&(s=n.length-1)):t.key==="Home"?s=0:t.key==="End"&&(s=n.length-1),this.setCurrentOption(n[s])}if(t.key?.length===1||t.key==="Backspace"){let n=this.getAllOptions();if(t.metaKey||t.ctrlKey||t.altKey)return;if(!this.open){if(t.key==="Backspace")return;this.show()}t.stopPropagation(),t.preventDefault(),clearTimeout(this.typeToSelectTimeout),this.typeToSelectTimeout=window.setTimeout(()=>this.typeToSelectString="",1e3),t.key==="Backspace"?this.typeToSelectString=this.typeToSelectString.slice(0,-1):this.typeToSelectString+=t.key.toLowerCase();for(let r of n)if(r.label.toLowerCase().startsWith(this.typeToSelectString)){this.setCurrentOption(r);break}}}},this.handleDocumentMouseDown=t=>{let e=t.composedPath();this&&!e.includes(this)&&this.hide()}}static get validators(){let t=[od({validationElement:Object.assign(document.createElement("select"),{required:!0})})];return[...super.validators,...t]}get validationTarget(){return this.valueInput}set defaultValue(t){this._defaultValue=this.convertDefaultValue(t)}get defaultValue(){return this.convertDefaultValue(this._defaultValue)}rawValuesEqual(t,e){return t==null&&e==null?!0:t==null||e==null||t.length!==e.length?!1:t.every((i,o)=>i===e[o])}convertDefaultValue(t){return!(this.multiple||this.hasAttribute("multiple"))&&Array.isArray(t)&&(t=t[0]),t}set value(t){let e=this.value;t instanceof FormData&&(t=t.getAll(this.name)),t!=null&&!Array.isArray(t)&&(t=[t]);let i=this._value;this._value=t??null,this.rawValuesEqual(i,this._value)||(this.valueHasChanged=!0,this.requestUpdate("value",e))}get value(){let t=this._value??this.defaultValue??null;t!=null&&(t=Array.isArray(t)?t:[t]),this.optionValues=new Set(this.getAllOptions().filter(i=>!i.disabled).map(i=>i.value));let e=t;return t!=null&&(e=t.filter(i=>this.optionValues.has(i)),e=this.multiple?e:e[0],e=e??null),e}handleSizeChange(){ke(this.localName,this.size)}connectedCallback(){super.connectedCallback(),this.processSlotChange(),this.open=!1}disconnectedCallback(){super.disconnectedCallback(),this.openTransition.controller?.abort(),this.openTransition={open:!1},this.popup?.popup?.classList.remove("show","hide"),this.listbox&&(this.listbox.hidden=!0),this.popup&&(this.popup.active=!1),ye(this),this.cachedOptions=null}updateDefaultValue(){let e=this.getAllOptions().filter(i=>i.hasAttribute("selected")||i.defaultSelected);if(e.length>0){let i=e.map(o=>o.value);this._defaultValue=this.multiple?i:i[0]}this.hasAttribute("value")&&(this._defaultValue=this.getAttribute("value")||null)}handleFocus(){this.displayInput.setSelectionRange(0,0)}handleLabelClick(){this.displayInput.focus()}handleComboboxClick(t){t.preventDefault()}handleComboboxMouseDown(t){let i=t.composedPath().some(o=>o instanceof Element&&o.tagName.toLowerCase()==="wa-button");this.disabled||i||(t.preventDefault(),this.displayInput.focus({preventScroll:!0}),this.open=!this.open)}handleComboboxKeyDown(t){t.stopPropagation(),this.handleDocumentKeyDown(t)}handleClearClick(t){t.stopPropagation(),this.hasInteracted=!0,this.valueHasChanged=!0,this.value!==null&&(this.displayLabel="",this.selectionOrder.clear(),this.setSelectedOptions([]),this.displayInput.focus({preventScroll:!0}),this.updateComplete.then(()=>{this.dispatchEvent(new id),this.dispatchEvent(new InputEvent("input",{bubbles:!0,composed:!0})),this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0}))}))}handleClearMouseDown(t){t.stopPropagation(),t.preventDefault()}handleOptionClick(t){let i=t.target.closest("wa-option");i&&!i.disabled&&!this.disabled&&(this.hasInteracted=!0,this.valueHasChanged=!0,this.multiple?this.toggleOptionSelection(i):this.setSelectedOptions(i),this.updateComplete.then(()=>this.displayInput.focus({preventScroll:!0})),this.requestUpdate("value"),this.updateComplete.then(()=>{this.dispatchEvent(new InputEvent("input",{bubbles:!0,composed:!0})),this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0}))}),this.multiple||(this.hide(),this.displayInput.focus({preventScroll:!0})))}handleDefaultSlotChange(){this.slotChangePending||(this.slotChangePending=!0,queueMicrotask(()=>{this.slotChangePending=!1,this.processSlotChange()}))}processSlotChange(){if(customElements.get("wa-option")||customElements.whenDefined("wa-option").then(()=>this.handleDefaultSlotChange()),this.didSSR&&!this.hasUpdated){this.updateComplete.then(()=>{this.handleDefaultSlotChange()});return}this.cachedOptions=null;let t=this.getAllOptions();this.updateDefaultValue();let e=this.value;if(e==null||!this.valueHasChanged&&!this.hasInteracted){this.selectionChanged();return}Array.isArray(e)||(e=[e]);let i=t.filter(o=>e.includes(o.value));this.setSelectedOptions(i)}handleTagRemove(t,e){if(t.stopPropagation(),this.disabled)return;this.hasInteracted=!0,this.valueHasChanged=!0;let i=e;if(!i){let o=t.target.closest("wa-tag[data-value]");if(o){let n=o.dataset.value;i=this.selectedOptions.find(r=>r.value===n)}}i&&(this.toggleOptionSelection(i,!1),this.updateComplete.then(()=>{this.dispatchEvent(new InputEvent("input",{bubbles:!0,composed:!0})),this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0}))}))}getAllOptions(){return this.cachedOptions?this.cachedOptions:this?.querySelectorAll?(this.cachedOptions=[...this.querySelectorAll("wa-option")],this.cachedOptions):[]}getFirstOption(){return this.querySelector("wa-option")}setCurrentOption(t){this.getAllOptions().forEach(i=>{i.current=!1,i.tabIndex=-1}),t&&(this.currentOption=t,t.current=!0,t.tabIndex=0,t.focus({preventScroll:!0}),this.open&&!this.listbox.hidden&&Os(t,this.listbox,"vertical","auto"))}setSelectedOptions(t){let e=this.getAllOptions(),i=Array.isArray(t)?t:[t];e.forEach(o=>{i.includes(o)||(o.selected=!1)}),i.length&&i.forEach(o=>o.selected=!0),this.selectionChanged()}toggleOptionSelection(t,e){e===!0||e===!1?t.selected=e:t.selected=!t.selected,this.selectionChanged()}selectionChanged(){let e=this.getAllOptions().filter(s=>{if(!this.hasInteracted&&!this.valueHasChanged){let a=this.defaultValue,l=Array.isArray(a)?a:[a];return s.hasAttribute("selected")||s.defaultSelected||s.selected||l?.includes(s.value)}return s.selected}),i=new Set(e.map(s=>s.value));for(let s of this.selectionOrder.keys())i.has(s)||this.selectionOrder.delete(s);let n=(this.selectionOrder.size>0?Math.max(...this.selectionOrder.values()):-1)+1;for(let s of e)this.selectionOrder.has(s.value)||this.selectionOrder.set(s.value,n++);this.selectedOptions=e.sort((s,a)=>{let l=this.selectionOrder.get(s.value)??0,h=this.selectionOrder.get(a.value)??0;return l-h});let r=new Set(this.selectedOptions.map(s=>s.value));if(r.size>0||this._value){let s=this._value;if(this._value==null){let a=this.defaultValue??[];this._value=Array.isArray(a)?a:[a]}this._value=this._value?.filter(a=>!this.optionValues?.has(a))??null,this._value?.unshift(...r),this.requestUpdate("value",s)}if(this.multiple)this.placeholder&&!this.value?.length?this.displayLabel="":this.displayLabel=this.localize.term("numOptionsSelected",this.selectedOptions.length);else{let s=this.selectedOptions[0];this.displayLabel=s?.label??""}this.updateComplete.then(()=>{this.updateValidity()})}get tags(){return this.selectedOptions.map((t,e)=>{if(e<this.maxOptionsVisible||this.maxOptionsVisible<=0){let i=this.getTag(t,e);return i?typeof i=="string"?nd(i):i:null}else if(e===this.maxOptionsVisible)return P`
          <wa-tag
            part="tag"
            exportparts="
              content:tag__content,
              remove-button:tag__remove-button,
              remove-button__base:tag__remove-button__base,
              remove-button__button:tag__remove-button__button
            "
            ?pill=${this.pill}
            size=${this.size}
            >+${this.selectedOptions.length-e}</wa-tag
          >
        `;return null})}updated(t){super.updated(t),(t.has("value")||t.has("displayLabel"))&&this.customStates.set("blank",!this.value&&!this.displayLabel)}handleDisabledChange(){this.disabled&&this.open&&(this.open=!1,this.handleOpenChange())}handleValueChange(){let t=this.getAllOptions(),e=Array.isArray(this.value)?this.value:[this.value],i=t.filter(o=>e.includes(o.value));this.setSelectedOptions(i),this.updateValidity()}async handleOpenChange(){this.disabled&&this.open&&(this.open=!1);let t=this.open&&!this.disabled;if(!this.isConnected||this.openTransition.open===t)return this.openAnimation;t&&this.setCurrentOption(this.selectedOptions[0]||this.getFirstOption());let e=t?new Me:new Pe(void 0,{cancelable:!this.disabled});if(this.dispatchEvent(e),e.defaultPrevented)return this.open=this.openTransition.open,this.openAnimation;if(!this.isConnected||(this.open&&!this.disabled)!==t)return this.openAnimation;this.disabled&&(this.open=!1),this.openTransition.controller?.abort();let i=new AbortController;this.openTransition={open:t,controller:i};let{signal:o}=i,n=()=>!o.aborted&&this.isConnected&&this.open===t;if(t){document.addEventListener("focusin",this.handleDocumentFocusIn,{signal:o}),document.addEventListener("keydown",this.handleDocumentKeyDown,{signal:o}),document.addEventListener("mousedown",this.handleDocumentMouseDown,{signal:o}),pi(this);let s=this.getRootNode();s!==document&&s.addEventListener("focusin",this.handleDocumentFocusIn,{signal:o}),this.listbox.hidden=!1,this.popup.active=!0,requestAnimationFrame(()=>{n()&&this.setCurrentOption(this.currentOption)})}else ye(this);this.popup.popup.classList.remove("show","hide");let r=this.openAnimation;return this.openAnimation=(async()=>{await r,n()&&(await Xt(this.popup.popup,t?"show":"hide"),n()&&(t&&this.currentOption&&Os(this.currentOption,this.listbox,"vertical","auto"),t||(this.listbox.hidden=!0,this.popup.active=!1),this.dispatchEvent(t?new Fe:new De)))})(),this.openAnimation}async show(){if(this.disabled){this.open=!1;return}if(this.isConnected)return this.open=!0,await this.updateComplete,this.handleOpenChange()}async hide(){if(this.open=!1,!!this.isConnected)return await this.updateComplete,this.openAnimation}focus(t){this.displayInput.focus(t)}blur(){this.displayInput.blur()}formResetCallback(){this.selectionOrder.clear(),this.value=this.defaultValue,super.formResetCallback(),this.handleValueChange(),this.updateComplete.then(()=>{this.dispatchEvent(new InputEvent("input",{bubbles:!0,composed:!0})),this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0}))})}render(){let t=this.hasSlotController.test("label","withLabel"),e=this.hasSlotController.test("hint","withHint"),i=this.label?!0:!!t,o=this.hint?!0:!!e,n=(this.hasUpdated||!1)&&this.withClear&&!this.disabled&&(this.displayLabel||this.value&&this.value.length>0);return P`
      <div
        part="form-control"
        class=${Bt({"form-control":!0,"form-control-has-label":i})}
      >
        <label
          id="label"
          part="form-control-label label"
          class=${Bt({label:!0,"has-label":i})}
          aria-hidden=${i?"false":"true"}
          @click=${this.handleLabelClick}
        >
          <slot name="label">${this.label}</slot>
        </label>

        <div part="form-control-input" class="form-control-input">
          <wa-popup
            class=${Bt({select:!0,open:this.open,disabled:this.disabled,enabled:!this.disabled,multiple:this.multiple,"has-selection":this.selectedOptions.length>0})}
            placement=${this.placement}
            flip
            shift
            sync="width"
            auto-size="vertical"
            auto-size-padding="10"
          >
            <div
              part="combobox"
              class="combobox"
              slot="anchor"
              @keydown=${this.handleComboboxKeyDown}
              @mousedown=${this.handleComboboxMouseDown}
              @click=${this.handleComboboxClick}
            >
              <slot part="start" name="start" class="start"></slot>

              <input
                part="display-input"
                class="display-input"
                type="text"
                placeholder=${this.placeholder}
                .disabled=${this.disabled}
                .value=${this.displayLabel}
                ?required=${this.required}
                autocomplete="off"
                spellcheck="false"
                autocapitalize="off"
                readonly
                aria-invalid=${!this.validity.valid}
                aria-controls="listbox"
                aria-expanded=${this.open?"true":"false"}
                aria-haspopup="listbox"
                aria-labelledby="label"
                aria-disabled=${this.disabled?"true":"false"}
                aria-describedby="hint"
                role="combobox"
                tabindex="0"
                @focus=${this.handleFocus}
              />

              <!-- Tags need to wait for first hydration before populating otherwise it will create a hydration mismatch. -->
              ${this.multiple&&this.hasUpdated?P`<div part="tags" class="tags" @wa-remove=${this.handleTagRemove}>${this.tags}</div>`:""}

              <input
                class="value-input"
                type="text"
                ?disabled=${this.disabled}
                ?required=${this.required}
                .value=${Array.isArray(this.value)?this.value.join(", "):this.value}
                tabindex="-1"
                aria-hidden="true"
                @focus=${()=>this.focus()}
              />

              ${n?P`
                    <button
                      part="clear-button"
                      type="button"
                      aria-label=${this.localize.term("clearEntry")}
                      @mousedown=${this.handleClearMouseDown}
                      @click=${this.handleClearClick}
                      tabindex="-1"
                    >
                      <slot name="clear-icon">
                        <wa-icon name="circle-xmark" library="system" variant="regular"></wa-icon>
                      </slot>
                    </button>
                  `:""}

              <slot name="end" part="end" class="end"></slot>

              <slot name="expand-icon" part="expand-icon" class="expand-icon">
                <wa-icon library="system" name="chevron-down" variant="solid"></wa-icon>
              </slot>
            </div>

            <div
              id="listbox"
              role="listbox"
              aria-expanded=${this.open?"true":"false"}
              aria-multiselectable=${this.multiple?"true":"false"}
              aria-labelledby="label"
              part="listbox"
              class="listbox"
              tabindex="-1"
              @mouseup=${this.handleOptionClick}
            >
              <slot @slotchange=${this.handleDefaultSlotChange}></slot>
            </div>
          </wa-popup>
        </div>

        <slot
          id="hint"
          name="hint"
          part="hint"
          class=${Bt({"has-slotted":o})}
          aria-hidden=${o?"false":"true"}
          >${this.hint}</slot
        >
      </div>
    `}};et.css=[ed,Nr,Ue];u([j(".select")],et.prototype,"popup",2);u([j(".combobox")],et.prototype,"combobox",2);u([j(".display-input")],et.prototype,"displayInput",2);u([j(".value-input")],et.prototype,"valueInput",2);u([j(".listbox")],et.prototype,"listbox",2);u([Et()],et.prototype,"displayLabel",2);u([Et()],et.prototype,"currentOption",2);u([Et()],et.prototype,"selectedOptions",2);u([f({reflect:!0})],et.prototype,"name",2);u([f({attribute:!1})],et.prototype,"defaultValue",1);u([f({attribute:"value",reflect:!1})],et.prototype,"value",1);u([f({reflect:!0})],et.prototype,"size",2);u([st("size")],et.prototype,"handleSizeChange",1);u([f()],et.prototype,"placeholder",2);u([f({type:Boolean,reflect:!0})],et.prototype,"multiple",2);u([f({attribute:"max-options-visible",type:Number})],et.prototype,"maxOptionsVisible",2);u([f({type:Boolean})],et.prototype,"disabled",2);u([f({attribute:"with-clear",type:Boolean})],et.prototype,"withClear",2);u([f({type:Boolean,reflect:!0})],et.prototype,"open",2);u([f({reflect:!0})],et.prototype,"appearance",2);u([f({type:Boolean,reflect:!0})],et.prototype,"pill",2);u([f()],et.prototype,"label",2);u([f({reflect:!0})],et.prototype,"placement",2);u([f({attribute:"hint"})],et.prototype,"hint",2);u([f({attribute:"with-label",type:Boolean})],et.prototype,"withLabel",2);u([f({attribute:"with-hint",type:Boolean})],et.prototype,"withHint",2);u([f({type:Boolean,reflect:!0})],et.prototype,"required",2);u([f({attribute:!1})],et.prototype,"getTag",2);u([st("disabled",{waitUntilFirstUpdate:!0})],et.prototype,"handleDisabledChange",1);u([st("value",{waitUntilFirstUpdate:!0})],et.prototype,"handleValueChange",1);u([st("open",{waitUntilFirstUpdate:!0})],et.prototype,"handleOpenChange",1);et=u([at("wa-select")],et);et.disableWarning?.("change-in-update")});var ld,_a=y(()=>{ld=class extends Event{constructor(){super("wa-remove",{bubbles:!0,cancelable:!1,composed:!0})}}});var cd,Ta=y(()=>{K();cd=Y`
  @layer wa-component {
    :host {
      display: inline-flex;
      gap: 0.5em;
      border-radius: var(--wa-border-radius-m);
      align-items: center;
      background-color: var(--wa-color-fill-quiet, var(--wa-color-neutral-fill-quiet));
      border-color: var(--wa-color-border-normal, var(--wa-color-neutral-border-normal));
      border-style: var(--wa-border-style);
      border-width: var(--wa-border-width-s);
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      font-size: inherit;
      line-height: 1;
      white-space: nowrap;
      user-select: none;
      -webkit-user-select: none;
      height: calc(var(--wa-form-control-height) * 0.8);
      line-height: calc(var(--wa-form-control-height) - var(--wa-form-control-border-width) * 2);
      padding: 0 0.75em;
    }

    /* Appearance modifiers */
    :host([appearance='outlined']) {
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      background-color: transparent;
      border-color: var(--wa-color-border-loud, var(--wa-color-neutral-border-loud));
    }

    :host([appearance='filled']) {
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      background-color: var(--wa-color-fill-quiet, var(--wa-color-neutral-fill-quiet));
      border-color: transparent;
    }

    :host([appearance='filled-outlined']) {
      color: var(--wa-color-on-quiet, var(--wa-color-neutral-on-quiet));
      background-color: var(--wa-color-fill-quiet, var(--wa-color-neutral-fill-quiet));
      border-color: var(--wa-color-border-normal, var(--wa-color-neutral-border-normal));
    }

    :host([appearance='accent']) {
      color: var(--wa-color-on-loud, var(--wa-color-neutral-on-loud));
      background-color: var(--wa-color-fill-loud, var(--wa-color-neutral-fill-loud));
      border-color: transparent;
    }
  }

  .content {
    font-size: var(--wa-font-size-smaller);
  }

  [part='remove-button'] {
    line-height: 1;
  }

  [part='remove-button']::part(button) {
    padding: 0;
    height: 1em;
    width: 1em;
    color: currentColor;
  }

  @media (hover: hover) {
    :host(:hover) > [part='remove-button']::part(button) {
      background-color: transparent;
      color: color-mix(in oklab, currentColor, var(--wa-color-mix-hover));
    }
  }

  :host(:active) > [part='remove-button']::part(button) {
    background-color: transparent;
    color: color-mix(in oklab, currentColor, var(--wa-color-mix-active));
  }

  /*
   * Pill modifier
   */
  :host([pill]) {
    border-radius: var(--wa-border-radius-pill);
  }
`});var Ti,hd=y(()=>{_a();Ta();le();Te();Ui();It();Mt();yt();ut();K();qt();Ti=class extends ht{constructor(){super(...arguments),this.localize=new _t(this),this.variant="neutral",this.appearance="filled-outlined",this.size="m",this.pill=!1,this.withRemove=!1}handleSizeChange(){ke(this.localName,this.size)}handleRemoveClick(){this.dispatchEvent(new ld)}render(){return P`
      <slot part="content" class="content"></slot>

      ${this.withRemove?P`
            <wa-button
              part="remove-button"
              exportparts="base:remove-button__base, button:remove-button__button"
              class="remove"
              appearance="plain"
              size=${this.size}
              @click=${this.handleRemoveClick}
              tabindex="-1"
            >
              <wa-icon name="xmark" library="system" variant="solid" label=${this.localize.term("remove")}></wa-icon>
            </wa-button>
          `:""}
    `}};Ti.css=[cd,No,Ue];u([f({reflect:!0})],Ti.prototype,"variant",2);u([f({reflect:!0})],Ti.prototype,"appearance",2);u([f({reflect:!0})],Ti.prototype,"size",2);u([st("size")],Ti.prototype,"handleSizeChange",1);u([f({type:Boolean,reflect:!0})],Ti.prototype,"pill",2);u([f({attribute:"with-remove",type:Boolean})],Ti.prototype,"withRemove",2);Ti=u([at("wa-tag")],Ti)});var dd=y(()=>{ad();hd();_a();Ta();La();Sa();Br();ao();ge();be();we();ve();Aa();In();zn();$n();ei();Ea();On();Us();Ws();br();Fo();uo();Bo();le();xe();Te();Ui();fr();Jt();fi();oi();It();Mt();ii();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var ud,za=y(()=>{K();ud=Y`
  :host {
    --height: var(--wa-form-control-toggle-size);
    --width: calc(var(--height) * 1.75);
    --thumb-size: 0.75em;

    display: inline-flex;
    line-height: var(--wa-form-control-value-line-height);
  }

  label {
    position: relative;
    display: flex;
    align-items: center;
    font: inherit;
    color: var(--wa-form-control-value-color);
    vertical-align: middle;
    cursor: pointer;
  }

  .switch {
    flex: 0 0 auto;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    width: var(--width);
    height: var(--height);
    background-color: var(--wa-form-control-background-color);
    border-color: var(--wa-form-control-border-color);
    border-radius: var(--height);
    border-style: var(--wa-form-control-border-style);
    border-width: var(--wa-form-control-border-width);
    transition-property: translate, background, border-color, box-shadow;
    transition-duration: var(--wa-transition-normal);
    transition-timing-function: var(--wa-transition-easing);
  }

  :host([did-ssr]:not(:defined)) .switch {
    transition-property: unset;
    transition-duration: unset;
    transition-timing-function: unset;
  }

  .switch .thumb {
    aspect-ratio: 1 / 1;
    width: var(--thumb-size);
    height: var(--thumb-size);
    background-color: var(--wa-form-control-border-color);
    border-radius: 50%;
    translate: calc((var(--width) - var(--height)) / -2);
    transition: inherit;
  }
  .switch .thumb:dir(rtl) {
    translate: calc((var(--width) - var(--height)) / 2);
  }

  .input {
    position: absolute;
    opacity: 0;
    padding: 0;
    margin: 0;
    pointer-events: none;
  }

  /* Focus */
  label:not(.disabled) .input:focus-visible ~ [part~='control'] {
    outline: var(--wa-focus-ring);
    outline-offset: var(--wa-focus-ring-offset);
  }

  /* Checked */
  .checked .switch {
    background-color: var(--wa-form-control-activated-color);
    border-color: var(--wa-form-control-activated-color);
  }

  .checked .switch .thumb {
    background-color: var(--wa-color-surface-default);
    translate: calc((var(--width) - var(--height)) / 2);
  }
  .checked .switch .thumb:dir(rtl) {
    translate: calc((var(--width) - var(--height)) / -2);
  }

  /* Disabled */
  label:has(> :disabled) {
    opacity: 0.5;
    cursor: not-allowed;
  }

  [part~='label'] {
    display: inline-block;
    line-height: var(--height);
    margin-inline-start: 0.5em;
    user-select: none;
    -webkit-user-select: none;
  }

  :host([required]) [part~='label']::after {
    content: var(--wa-form-control-required-content);
    color: var(--wa-form-control-required-content-color);
    margin-inline-start: var(--wa-form-control-required-content-offset);
  }

  @media (forced-colors: active) {
    :checked:enabled + .switch:hover .thumb,
    :checked + .switch .thumb {
      background-color: ButtonText;
    }
  }
`});var pd,md=y(()=>{ti();fn();Js();pd=qi(class extends mi{constructor(t){if(super(t),t.type!==_e.PROPERTY&&t.type!==_e.ATTRIBUTE&&t.type!==_e.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!Zc(t))throw Error("`live` bindings can only contain a single expression")}render(t){return t}update(t,[e]){if(e===Yt||e===wt)return e;let i=t.element,o=t.name;if(t.type===_e.PROPERTY){if(e===i[o])return Yt}else if(t.type===_e.BOOLEAN_ATTRIBUTE){if(!!e===i.hasAttribute(o))return Yt}else if(t.type===_e.ATTRIBUTE&&i.getAttribute(o)===e+"")return Yt;return Gc(t),e}})});var fd=y(()=>{md()});var Ut,gd=y(()=>{za();On();Fo();uo();le();xe();Te();It();Mt();ut();K();qt();Si();ho();fd();Ut=class extends ae{constructor(){super(...arguments),this.hasSlotController=new Ne(this,"hint"),this.localize=new _t(this),this.title="",this.name=null,this._value=this.getAttribute("value")??null,this.size="m",this.disabled=!1,this._checked=null,this.defaultChecked=this.hasAttribute("checked"),this.required=!1,this.hint="",this.withHint=!1}static get validators(){return[...super.validators,pr()]}get value(){return this._value??"on"}set value(t){this._value=t}handleSizeChange(){ke(this.localName,this.size)}get checked(){return this.valueHasChanged?!!this._checked:this._checked??this.defaultChecked}set checked(t){this._checked=!!t,this.valueHasChanged=!0}handleClick(){this.hasInteracted=!0,this.checked=!this.checked,this.updateComplete.then(()=>{this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0}))})}handleKeyDown(t){let e=this.localize.dir()==="rtl";if(t.key==="ArrowLeft"){if(t.preventDefault(),this.checked===e)return;this.checked=e,this.updateComplete.then(()=>{this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0})),this.dispatchEvent(new InputEvent("input",{bubbles:!0,composed:!0}))})}if(t.key==="ArrowRight"){if(t.preventDefault(),this.checked===!e)return;this.checked=!e,this.updateComplete.then(()=>{this.dispatchEvent(new Event("change",{bubbles:!0,composed:!0})),this.dispatchEvent(new InputEvent("input",{bubbles:!0,composed:!0}))})}}willUpdate(t){super.willUpdate(t),(t.has("value")||t.has("checked")||t.has("defaultChecked")||t.has("disabled"))&&this.handleValueOrCheckedChange()}handleValueOrCheckedChange(){if(this.didSSR&&!this.hasUpdated){this.updateComplete.then(()=>{this.handleValueOrCheckedChange()});return}this.setValue(this.checked?this.value:null,this._value),this.updateValidity()}handleStateChange(){this.hasUpdated&&(this.input.checked=this.checked),this.customStates.set("checked",this.checked),this.updateValidity()}handleDisabledChange(){this.updateValidity()}click(){this.input.click()}focus(t){this.input.focus(t)}blur(){this.input.blur()}setValue(t,e){if(!this.checked){this.internals.setFormValue(null,null);return}this.internals.setFormValue(t??"on",e)}formResetCallback(){this._checked=null,super.formResetCallback(),this.handleValueOrCheckedChange()}render(){let t=this.hasSlotController.test("hint","withHint"),e=this.hint?!0:!!t,i=this.didSSR&&!this.hasUpdated?this.checked:this.defaultChecked,o=this.didSSR&&!this.hasUpdated?null:pd(this.checked);return P`
      <label
        part="base switch"
        class=${Bt({checked:this.checked,disabled:this.disabled})}
      >
        <input
          class="input"
          type="checkbox"
          title=${this.title}
          name=${lt(this.name)}
          value=${lt(this.value)}
          .checked=${lt(o)}
          ?checked=${i}
          ?disabled=${this.disabled}
          ?required=${this.required}
          role="switch"
          aria-checked=${this.checked?"true":"false"}
          aria-describedby="hint"
          @click=${this.handleClick}
          @keydown=${this.handleKeyDown}
        />

        <span part="control" class="switch">
          <span part="thumb" class="thumb"></span>
        </span>

        <slot part="label" class="label"></slot>
      </label>

      <slot
        id="hint"
        name="hint"
        part="hint"
        class=${Bt({"has-slotted":e})}
        aria-hidden=${e?"false":"true"}
        >${this.hint}</slot
      >
    `}};Ut.shadowRootOptions={...ae.shadowRootOptions,delegatesFocus:!0};Ut.css=[Nr,Ue,ud];u([j('input[type="checkbox"]')],Ut.prototype,"input",2);u([f()],Ut.prototype,"title",2);u([f({reflect:!0})],Ut.prototype,"name",2);u([f({reflect:!0})],Ut.prototype,"value",1);u([f({reflect:!0})],Ut.prototype,"size",2);u([st("size")],Ut.prototype,"handleSizeChange",1);u([f({type:Boolean})],Ut.prototype,"disabled",2);u([f({type:Boolean,attribute:!1})],Ut.prototype,"checked",1);u([f({type:Boolean,attribute:"checked",reflect:!0})],Ut.prototype,"defaultChecked",2);u([f({type:Boolean,reflect:!0})],Ut.prototype,"required",2);u([f({attribute:"hint"})],Ut.prototype,"hint",2);u([f({attribute:"with-hint",type:Boolean})],Ut.prototype,"withHint",2);u([st(["checked","defaultChecked"])],Ut.prototype,"handleStateChange",1);u([st("disabled",{waitUntilFirstUpdate:!0})],Ut.prototype,"handleDisabledChange",1);Ut=u([at("wa-switch")],Ut);Ut.disableWarning?.("change-in-update")});var bd=y(()=>{gd();za();On();Fo();uo();Bo();le();xe();Te();It();Mt();ii();yt();ut();});var wd,$a=y(()=>{K();wd=Y`
  :host {
    --gap: var(--wa-space-s);
    --width: 28rem;
    --reorder-duration: var(--wa-transition-normal);

    display: flex;
    flex-direction: column;
    position: fixed;
    width: var(--width);
    height: 100dvh;
    max-height: 100dvh;
    margin: 0;
    padding: var(--wa-space-m);
    overflow-y: auto;
    gap: var(--gap);
    border: none;
    background: transparent;
    pointer-events: none;
    scrollbar-width: thin;

    /* Reset inset properties so placement changes work correctly */
    inset-block-start: auto;
    inset-block-end: auto;
    inset-inline-start: auto;
    inset-inline-end: auto;
    translate: none;
    align-content: normal;
    justify-content: normal;
  }

  :host(:not(:popover-open)) {
    display: none;
  }

  /* Placement positioning using logical properties for RTL support */
  :host([placement='top-start']) {
    inset-block-start: 0;
    inset-inline-start: 0;
  }

  :host([placement='top-center']) {
    inset-block-start: 0;
    inset-inline-start: 50%;
    translate: -50% 0;
  }

  :host([placement='top-end']) {
    inset-block-start: 0;
    inset-inline-start: auto;
    inset-inline-end: 0;
  }

  :host([placement='bottom-start']) {
    inset-block-end: 0;
    inset-inline-start: 0;
    align-content: end;
  }

  :host([placement='bottom-center']) {
    inset-block-end: 0;
    inset-inline-start: 50%;
    translate: -50% 0;
    align-content: end;
  }

  :host([placement='bottom-end']) {
    inset-block-end: 0;
    inset-inline-start: auto;
    inset-inline-end: 0;
    align-content: end;
  }

  /* Bottom placements: justify content to end */
  :host([placement^='bottom']) {
    justify-content: end;
  }

  .stack {
    display: flex;
    flex-direction: column;
    gap: var(--gap);
    width: 100%;
    pointer-events: auto;
  }

  /* Bottom placements: reverse stack order so newest appears at bottom */
  :host([placement^='bottom']) .stack {
    flex-direction: column-reverse;
  }

  /* Mobile: full width */
  @media (max-width: 480px) {
    :host {
      width: 100%;
      padding: var(--wa-space-s);
    }
  }
`});function $m(){if(qr+=1,Pn||typeof document>"u")return;let t=document.createElement("div");t.id=qo("wa-toast-live-region-"),t.setAttribute("data-wa-toast-live-region",""),t.style.cssText=`
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    white-space: nowrap;
    clip-path: inset(50%);
    pointer-events: none;
    top: 0;
    left: 0;
  `,document.body.append(t),Pn=t}function Im(){qr=Math.max(0,qr-1),!(qr>0)&&(Pn?.remove(),Pn=null)}function Rm(t,e){if(typeof document>"u")return;let i=Pn;if(!i)return;let o=t.trim();if(!o)return;let n=document.createElement("div");n.setAttribute("role",e==="danger"?"alert":"status"),n.setAttribute("aria-live",e==="danger"?"assertive":"polite"),n.setAttribute("aria-atomic","true"),i.append(n),requestAnimationFrame(()=>{requestAnimationFrame(()=>{n.textContent=o})}),setTimeout(()=>n.remove(),1e3)}var Pn,qr,Vo,vd=y(()=>{$a();Li();Jt();yt();ut();K();qt();Pn=null,qr=0;Vo=class extends ht{constructor(){super(...arguments),this.activatedToastItems=new WeakSet,this.positionCache=new Map,this.placement="top-end",this.handleDocumentKeyDown=async t=>{if(await new Promise(e=>setTimeout(e)),t.key==="Escape"&&!t.defaultPrevented){let e=this.getToastItems();e.length>0&&(t.preventDefault(),e[e.length-1]?.hide())}},this.handleAfterHide=async t=>{let e=t.target;e.parentElement===this&&(this.capturePositions(),e.remove(),await this.animatePositions()),this.getToastItems().length===0&&this.hideStack()}}connectedCallback(){super.connectedCallback(),this.popover="manual",$m(),document.addEventListener("keydown",this.handleDocumentKeyDown)}disconnectedCallback(){super.disconnectedCallback(),document.removeEventListener?.("keydown",this.handleDocumentKeyDown),Im()}handleSlotChange(){let t=this.getToastItems(),e=[];t.forEach(i=>{this.activatedToastItems.has(i)||e.push(i)}),e.length>0&&(this.capturePositions(),e.forEach(i=>{this.activatedToastItems.add(i),this.showStack(),i.startTimer(),this.announceToastItem(i)}),requestAnimationFrame(()=>this.animatePositions()))}announceToastItem(t){Rm(t.textContent??"",t.variant)}getToastItems(){return[...this.querySelectorAll(":scope > wa-toast-item")]}capturePositions(){this.positionCache.clear();for(let t of this.getToastItems())this.positionCache.set(t,t.getBoundingClientRect())}async animatePositions(){if(Ee()){this.positionCache.clear();return}let t=[];for(let e of this.getToastItems()){let i=this.positionCache.get(e);if(!i)continue;let o=e.getBoundingClientRect(),n=i.top-o.top;if(Math.abs(n)>1){let r=Ni(e,[{transform:`translateY(${n}px)`},{transform:"translateY(0)"}],{duration:200,easing:"cubic-bezier(0.2, 0, 0, 1)"});t.push(r)}}this.positionCache.clear(),await Promise.all(t)}showStack(){this.matches(":popover-open")||(this.showPopover(),this.customStates.set("visible",!0))}hideStack(){this.matches(":popover-open")&&(this.hidePopover(),this.customStates.set("visible",!1))}async create(t,e){let i={allowHtml:!1,duration:5e3,variant:"neutral",size:"m",...e},o=document.createElement("wa-toast-item");if(o.variant=i.variant,o.size=i.size,o.duration=i.duration,i.allowHtml?o.innerHTML=t:o.textContent=t,i.icon){let n=document.createElement("wa-icon");n.setAttribute("slot","icon"),typeof i.icon=="string"?n.setAttribute("name",i.icon):(n.setAttribute("name",i.icon.name),i.icon.library&&n.setAttribute("library",i.icon.library),i.icon.family&&n.setAttribute("family",i.icon.family),i.icon.variant&&n.setAttribute("variant",i.icon.variant)),o.prepend(n)}return this.activatedToastItems.add(o),this.capturePositions(),this.showStack(),this.prepend(o),await o.updateComplete,this.animatePositions(),o.startTimer(),this.announceToastItem(o),o}render(){return P`
      <div part="stack" class="stack" @wa-after-hide=${this.handleAfterHide}>
        <slot @slotchange=${this.handleSlotChange}></slot>
      </div>
    `}};Vo.css=wd;u([j(".stack")],Vo.prototype,"stack",2);u([f({reflect:!0})],Vo.prototype,"placement",2);Vo=u([at("wa-toast")],Vo)});var yd,Ur=y(()=>{K();yd=Y`
  :host {
    --accent-width: 4px;
    --show-duration: var(--wa-transition-normal);
    --hide-duration: var(--wa-transition-normal);
    --accent-color: var(--wa-color-fill-loud);

    display: block;
    pointer-events: auto;
  }

  /* Sizes */
  :host([size='xs']) {
    --padding: var(--wa-space-xs);
  }
  :host([size='s']),
  :host([size='small']) {
    --padding: var(--wa-space-s);
  }
  :host([size='m']),
  :host([size='medium']) {
    --padding: var(--wa-space-m);
  }
  :host([size='l']),
  :host([size='large']) {
    --padding: var(--wa-space-l);
  }
  :host([size='xl']) {
    --padding: var(--wa-space-xl);
  }

  .toast-item {
    display: flex;
    align-items: stretch;
    background: var(--wa-color-surface-raised);
    border: var(--wa-border-width-s) solid var(--wa-color-surface-border);
    border-radius: var(--wa-border-radius-m);
    box-shadow: var(--wa-shadow-l);
    overflow: hidden;
  }

  /* Animations */
  .toast-item.show {
    animation: toast-show var(--show-duration) var(--wa-transition-easing) forwards;
  }

  .toast-item.hide {
    animation: toast-hide var(--hide-duration) var(--wa-transition-easing) forwards;
  }

  @keyframes toast-show {
    from {
      opacity: 0;
      translate: 0 -0.5rem;
    }
    to {
      opacity: 1;
      translate: 0;
    }
  }

  @keyframes toast-hide {
    from {
      opacity: 1;
      translate: 0;
    }
    to {
      opacity: 0;
      translate: 0 -0.5rem;
    }
  }

  /* Accent line */
  .accent {
    flex: 0 0 auto;
    width: var(--accent-width);
    background: var(--accent-color);
  }

  /* Icon - only show if slot has content */
  .icon {
    display: flex;
    align-items: center;
    padding: var(--padding);
    padding-inline-end: 0;
    color: var(--accent-color);
    font-size: 1.25em;
  }

  .toast-item:not(.toast-item--has-icon) .icon {
    display: none;
  }

  /* Content */
  .content {
    flex: 1 1 auto;
    align-self: center;
    min-width: 0;
    padding: var(--padding);
    color: var(--wa-color-text-normal);
  }

  /* Close button */
  .close-button {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    justify-content: center;
    align-self: stretch;
    padding-inline: var(--padding);
    background: transparent;
    border: none;
    border-start-end-radius: var(--border-radius);
    border-end-end-radius: var(--border-radius);
    color: var(--wa-color-neutral-on-quiet);
    font-size: inherit;
    cursor: pointer;
    transition: background-color var(--wa-transition-fast);

    @media (hover: hover) {
      &:hover {
        color: color-mix(in oklab, currentColor, var(--wa-color-mix-hover));
      }
    }

    &:focus {
      outline: none;
    }

    &:focus-visible {
      outline: var(--wa-focus-ring);
      outline-offset: calc(var(--wa-focus-ring-width) * -1);
    }
  }

  /* Progress ring styling */
  wa-progress-ring {
    --size: var(--wa-form-control-height);
    --track-width: 0.125rem;
    --indicator-width: 0.125rem;
    --track-color: var(--wa-color-neutral-fill-quiet);
    --indicator-color: var(--accent-color);
    --indicator-transition-duration: 50ms;
  }

  /* Hide progress ring indicator when no duration */
  .toast-item:not(.toast-item--has-duration) wa-progress-ring {
    --track-color: transparent;
    --indicator-color: transparent;
  }

  /* Reduced motion */
  @media (prefers-reduced-motion: reduce) {
    .toast-item.show,
    .toast-item.hide {
      animation: none;
    }
  }
`});var hi,Ia=y(()=>{Ur();ge();be();we();ve();le();xe();Te();Ui();Jt();It();Mt();yt();ut();K();qt();Si();hi=class extends ht{constructor(){super(...arguments),this.hasSlotController=new Ne(this,"icon"),this.localize=new _t(this),this.animationFrame=null,this.startTime=null,this.isHovering=!1,this.isFocused=!1,this.timeLeft=100,this.variant="neutral",this.size="m",this.duration=5e3,this.withIcon=!1,this.tick=()=>{if(!this.startTime)return;let t=performance.now()-this.startTime,e=Math.min(t/this.duration,1);this.timeLeft=100*(1-e),e<1?this.animationFrame=requestAnimationFrame(this.tick):this.hide()},this.handlePointerEnter=t=>{(t.pointerType==="mouse"||t.pointerType==="pen")&&(this.isHovering=!0,this.pauseTimer())},this.handlePointerLeave=()=>{this.isHovering&&(this.isHovering=!1,this.resumeTimer())},this.handleFocusIn=()=>{this.isFocused=!0,this.pauseTimer()},this.handleFocusOut=()=>{this.isFocused=!1,this.resumeTimer()}}handleSizeChange(){ke(this.localName,this.size)}connectedCallback(){super.connectedCallback(),this.addEventListener("pointerenter",this.handlePointerEnter),this.addEventListener("pointerleave",this.handlePointerLeave)}disconnectedCallback(){super.disconnectedCallback(),this.stopTimer(),this.removeEventListener("pointerenter",this.handlePointerEnter),this.removeEventListener("pointerleave",this.handlePointerLeave)}async startTimer(){let t=new Me;this.dispatchEvent(t),!t.defaultPrevented&&(await this.updateComplete,await Xt(this.toastItemElement,"show"),this.dispatchEvent(new Fe),this.timeLeft=100,this.resumeTimer())}stopTimer(){this.animationFrame!==null&&(cancelAnimationFrame(this.animationFrame),this.animationFrame=null)}async hide(){this.stopTimer();let t=new Pe;this.dispatchEvent(t),!t.defaultPrevented&&(await Xt(this.toastItemElement,"hide"),this.dispatchEvent(new De),this.remove())}handleCloseClick(){this.hide()}pauseTimer(){this.stopTimer(),this.timeLeft=100}resumeTimer(){!this.isHovering&&!this.isFocused&&this.duration>0&&Number.isFinite(this.duration)&&(this.stopTimer(),this.startTime=performance.now(),this.tick())}render(){let t=this.hasUpdated?this.hasSlotController.test("icon"):this.withIcon,e=this.duration>0;return P`
      <div
        part="toast-item"
        class=${Bt({"toast-item":!0,"toast-item--has-icon":t,"toast-item--has-duration":e})}
      >
        <div part="accent" class="accent"></div>

        <div part="icon" class="icon">
          <slot name="icon"></slot>
        </div>

        <div part="content" class="content">
          <slot></slot>
        </div>

        <button
          part="close-button"
          class="close-button"
          type="button"
          aria-label=${this.localize.term("close")}
          @click=${this.handleCloseClick}
          @focusin=${this.handleFocusIn}
          @focusout=${this.handleFocusOut}
        >
          <wa-progress-ring
            part="progress-ring"
            exportparts="
              base:progress-ring__base,
              progress-ring:progress-ring__progress-ring,
              label:progress-ring__label,
              track:progress-ring__track,
              indicator:progress-ring__indicator
            "
            value=${this.timeLeft}
            aria-hidden="true"
          >
            <wa-icon
              part="close-icon"
              exportparts="svg:close-icon__svg"
              name="xmark"
              library="system"
              variant="solid"
            ></wa-icon>
          </wa-progress-ring>
        </button>
      </div>
    `}};hi.css=[yd,No,Ue];u([j(".toast-item")],hi.prototype,"toastItemElement",2);u([Et()],hi.prototype,"timeLeft",2);u([f({reflect:!0})],hi.prototype,"variant",2);u([f({reflect:!0})],hi.prototype,"size",2);u([st("size")],hi.prototype,"handleSizeChange",1);u([f({type:Number})],hi.prototype,"duration",2);u([f({attribute:"with-icon",type:Boolean})],hi.prototype,"withIcon",2);hi=u([at("wa-toast-item")],hi)});var xd,Hr=y(()=>{K();xd=Y`
  :host {
    --size: 8rem;
    --track-width: 0.25em; /* avoid using rems here */
    --track-color: var(--wa-color-neutral-fill-normal);
    --indicator-width: var(--track-width);
    --indicator-color: var(--wa-color-brand-fill-loud);
    --indicator-transition-duration: 0.35s;

    display: inline-flex;
  }

  .progress-ring {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    position: relative;
  }

  .image {
    width: var(--size);
    height: var(--size);
    rotate: -90deg;
    transform-origin: 50% 50%;
  }

  .track,
  .indicator {
    --radius: calc(var(--size) / 2 - max(var(--track-width), var(--indicator-width)) * 0.5);
    --circumference: calc(var(--radius) * 2 * 3.141592654);

    fill: none;
    r: var(--radius);
    cx: calc(var(--size) / 2);
    cy: calc(var(--size) / 2);
  }

  .track {
    stroke: var(--track-color);
    stroke-width: var(--track-width);
  }

  .indicator {
    stroke: var(--indicator-color);
    stroke-width: var(--indicator-width);
    stroke-linecap: round;
    transition-property: stroke-dashoffset;
    transition-duration: var(--indicator-transition-duration);
    stroke-dasharray: var(--circumference) var(--circumference);
    stroke-dashoffset: calc(var(--circumference) - var(--percentage) * var(--circumference));
  }

  .label {
    display: flex;
    align-items: center;
    justify-content: center;
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    text-align: center;
    user-select: none;
    -webkit-user-select: none;
  }
`});var Vi,Ra=y(()=>{Hr();Mt();yt();ut();K();qt();va();Vi=class extends ht{constructor(){super(...arguments),this.localize=new _t(this),this.value=0,this.label=""}updated(t){if(super.updated(t),t.has("value")){let e=parseFloat(getComputedStyle(this.indicator).getPropertyValue("r")),i=2*Math.PI*e,o=i-this.value/100*i;this.indicatorOffset=`${o}px`}}render(){return P`
      <div
        part="base progress-ring"
        class="progress-ring"
        role="progressbar"
        aria-label=${this.label.length>0?this.label:this.localize.term("progress")}
        aria-describedby="label"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow="${this.value}"
        style=${Wo({"--percentage":this.value/100})}
      >
        <svg class="image">
          <circle part="track" class="track"></circle>
          <circle
            part="indicator"
            class="indicator"
            style=${Wo({"stroke-dashoffset":this.indicatorOffset})}
          ></circle>
        </svg>

        <slot id="label" part="label" class="label"></slot>
      </div>
    `}};Vi.css=xd;u([j(".indicator")],Vi.prototype,"indicator",2);u([Et()],Vi.prototype,"indicatorOffset",2);u([f({type:Number,reflect:!0})],Vi.prototype,"value",2);u([f()],Vi.prototype,"label",2);Vi=u([at("wa-progress-ring")],Vi);Vi.disableWarning?.("change-in-update")});var kd=y(()=>{vd();$a();Ia();Ur();Ra();Hr();ge();be();we();ve();Li();le();xe();Te();Ui();Jt();fi();oi();It();Mt();ii();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var Cd=y(()=>{Ia();Ur();Ra();Hr();ge();be();we();ve();le();xe();Te();Ui();Jt();fi();oi();It();Mt();ii();je();Ve();ze();ce();We();He();ni();ri();yt();ut();});var Sd,Oa=y(()=>{K();Sd=Y`
  :host {
    --max-width: 30ch;

    /** These styles are added so we don't interfere in the DOM. */
    display: inline-block;
    position: absolute;

    /** Defaults for inherited CSS properties */
    color: var(--wa-tooltip-content-color);
    font-size: var(--wa-tooltip-font-size);
    line-height: var(--wa-tooltip-line-height);
    text-align: start;
    white-space: normal;
  }

  .tooltip {
    --arrow-size: var(--wa-tooltip-arrow-size);
    --arrow-color: var(--wa-tooltip-background-color);
  }

  .tooltip::part(popup) {
    z-index: 1000;
  }

  .tooltip[placement^='top']::part(popup) {
    transform-origin: bottom;
  }

  .tooltip[placement^='bottom']::part(popup) {
    transform-origin: top;
  }

  .tooltip[placement^='left']::part(popup) {
    transform-origin: right;
  }

  .tooltip[placement^='right']::part(popup) {
    transform-origin: left;
  }

  .body {
    display: block;
    width: max-content;
    max-width: var(--max-width);
    border-radius: var(--wa-tooltip-border-radius);
    background-color: var(--wa-tooltip-background-color);
    border: var(--wa-tooltip-border-width) var(--wa-tooltip-border-style) var(--wa-tooltip-border-color);
    padding: 0.25em 0.5em;
    user-select: none;
    -webkit-user-select: none;
  }

  .tooltip {
    --popup-border-width: var(--wa-tooltip-border-width);

    /* Inset box-shadow, not a border: Safari seams a clip-path edge that runs along a border. */
    &::part(arrow) {
      box-shadow: inset calc(-1 * var(--wa-tooltip-border-width)) calc(-1 * var(--wa-tooltip-border-width)) 0 0
        var(--wa-tooltip-border-color);
    }
  }
`});function Ld(t,e){for(;e;){if(e===t)return!0;e instanceof Element&&e.assignedSlot?e=e.assignedSlot:e.parentNode?e=e.parentNode:e instanceof ShadowRoot?e=e.host:e=null}return!1}var Rt,Ad=y(()=>{Oa();ge();be();we();ve();In();ei();Li();Jt();It();yt();ut();K();qt();Si();Rt=class extends ht{constructor(){super(...arguments),this.dismissedByPress=!1,this.placement="top",this.disabled=!1,this.distance=8,this.open=!1,this.skidding=0,this.showDelay=150,this.hideDelay=0,this.trigger="hover focus",this.withoutArrow=!1,this.for=null,this.anchor=null,this.eventController=new AbortController,this.openTransition={open:!1},this.handleBlur=()=>{this.dismissedByPress=!1,this.hasTrigger("focus")&&this.hide()},this.handleClick=t=>{if(this.hasTrigger("click")){this.open?this.hide():this.show();return}this.hasTrigger("manual")||t.detail===0&&this.lightDismiss()},this.handleFocus=()=>{this.dismissedByPress||this.hasTrigger("focus")&&this.show()},this.handlePointerDown=t=>{t.pointerType==="touch"||this.hasTrigger("click")||this.hasTrigger("manual")||this.lightDismiss()},this.handleDocumentKeyDown=t=>{this.hasTrigger("manual")||t.key==="Escape"&&this.open&&Be(this)&&(t.preventDefault(),t.stopPropagation(),this.hide())},this.handleDocumentClick=t=>{this.hasTrigger("manual")||this.anchor&&t.composedPath().includes(this.anchor)||this.hide()},this.handleMouseOver=()=>{this.dismissedByPress||this.hasTrigger("hover")&&(clearTimeout(this.hoverTimeout),this.hoverTimeout=window.setTimeout(()=>this.show(),this.showDelay))},this.handleMouseOut=t=>{let e=t.relatedTarget,i=!!(e&&this.anchor&&Ld(this.anchor,e)),o=!!(e&&Ld(this,e));i||o||(this.dismissedByPress=!1,this.hasTrigger("hover")&&(clearTimeout(this.hoverTimeout),this.hoverTimeout=window.setTimeout(()=>{this.hide()},this.hideDelay)))}}connectedCallback(){super.connectedCallback(),typeof document<"u"&&(this.eventController.signal.aborted&&(this.eventController=new AbortController),this.addEventListener("mouseout",this.handleMouseOut),this.dismissedByPress=!1,this.requestOpen(this.open),this.id||(this.id=qo("wa-tooltip-")),this.for&&this.anchor?(this.anchor=null,this.handleForChange()):this.for&&this.handleForChange())}disconnectedCallback(){super.disconnectedCallback(),document.removeEventListener("keydown",this.handleDocumentKeyDown),document.removeEventListener("click",this.handleDocumentClick),ye(this),this.eventController.abort(null),clearTimeout(this.hoverTimeout),this.openTransition={open:!1,promise:this.openTransition.promise},this.popup?.popup?.classList.remove("show-with-scale","hide-with-scale"),this.body&&(this.body.hidden=!0),this.popup&&(this.popup.active=!1),this.anchor&&this.removeFromAriaLabelledBy(this.anchor,this.id)}lightDismiss(){clearTimeout(this.hoverTimeout),this.dismissedByPress=!0,this.hide()}hasTrigger(t){return this.trigger.split(" ").includes(t)}addToAriaLabelledBy(t,e){let o=(t.getAttribute("aria-labelledby")||"").split(/\s+/).filter(Boolean);o.includes(e)||(o.push(e),t.setAttribute("aria-labelledby",o.join(" ")))}removeFromAriaLabelledBy(t,e){let n=(t.getAttribute("aria-labelledby")||"").split(/\s+/).filter(Boolean).filter(r=>r!==e);n.length>0?t.setAttribute("aria-labelledby",n.join(" ")):t.removeAttribute("aria-labelledby")}async handleOpenChange(){let t=this.openTransition,e=this.open;if(!this.isConnected||t.open===e)return t.promise;if(e&&this.disabled)return this.open=!1,t.promise;let i=e?new Me:new Pe(void 0,{cancelable:!this.disabled});if(this.dispatchEvent(i),this.openTransition!==t||this.open!==e)return this.openTransition.promise;if(i.defaultPrevented)return this.open=t.open,t.promise;let o={open:e};this.openTransition=o;let n=()=>this.isConnected&&this.openTransition===o&&this.open===e;return e?(this.hasTrigger("manual")||(document.addEventListener("keydown",this.handleDocumentKeyDown,{signal:this.eventController.signal}),document.addEventListener("click",this.handleDocumentClick,{signal:this.eventController.signal}),pi(this)),this.body.hidden=!1,this.popup.active=!0):(document.removeEventListener("keydown",this.handleDocumentKeyDown),document.removeEventListener("click",this.handleDocumentClick),ye(this)),this.popup.popup.classList.remove("show-with-scale","hide-with-scale"),o.promise=(async()=>{await t.promise,n()&&(await Xt(this.popup.popup,e?"show-with-scale":"hide-with-scale"),n()&&(e?this.popup.reposition():(this.popup.active=!1,this.body.hidden=!0),n()&&this.dispatchEvent(e?new Fe:new De)))})(),o.promise}handleForChange(){let t=this.getRootNode?.();if(!t)return;let e=this.for?t.getElementById?.(this.for):null,i=this.anchor;if(e===i)return;this.dismissedByPress=!1;let{signal:o}=this.eventController;e&&(this.addToAriaLabelledBy(e,this.id),e.addEventListener("blur",this.handleBlur,{capture:!0,signal:o}),e.addEventListener("focus",this.handleFocus,{capture:!0,signal:o}),e.addEventListener("click",this.handleClick,{signal:o}),e.addEventListener("pointerdown",this.handlePointerDown,{signal:o}),e.addEventListener("mouseover",this.handleMouseOver,{signal:o}),e.addEventListener("mouseout",this.handleMouseOut,{signal:o})),i&&(this.removeFromAriaLabelledBy(i,this.id),i.removeEventListener("blur",this.handleBlur,{capture:!0}),i.removeEventListener("focus",this.handleFocus,{capture:!0}),i.removeEventListener("click",this.handleClick),i.removeEventListener("pointerdown",this.handlePointerDown),i.removeEventListener("mouseover",this.handleMouseOver),i.removeEventListener("mouseout",this.handleMouseOut)),this.anchor=e}async handleOptionsChange(){this.hasUpdated&&(await this.updateComplete,this.popup.reposition())}handleDisabledChange(){this.disabled&&this.open&&this.hide()}async requestOpen(t){if(this.open=t,!!this.isConnected)return await this.updateComplete,this.handleOpenChange()}async show(){if(!this.disabled)return this.requestOpen(!0)}hide(){return this.requestOpen(!1)}render(){return P`
      <wa-popup
        part="base tooltip"
        exportparts="
          popup:base__popup,
          arrow:base__arrow,
          popup:tooltip__popup,
          arrow:tooltip__arrow
        "
        class=${Bt({tooltip:!0,"tooltip-open":this.open})}
        placement=${this.placement}
        distance=${this.distance}
        skidding=${this.skidding}
        flip
        shift
        ?arrow=${!this.withoutArrow}
        hover-bridge
        .anchor=${this.anchor}
      >
        <div part="body" class="body" hidden>
          <slot></slot>
        </div>
      </wa-popup>
    `}};Rt.css=Sd;Rt.dependencies={"wa-popup":ft};u([j("slot:not([name])")],Rt.prototype,"defaultSlot",2);u([j(".body")],Rt.prototype,"body",2);u([j("wa-popup")],Rt.prototype,"popup",2);u([f()],Rt.prototype,"placement",2);u([f({type:Boolean,reflect:!0})],Rt.prototype,"disabled",2);u([f({type:Number})],Rt.prototype,"distance",2);u([f({type:Boolean,reflect:!0})],Rt.prototype,"open",2);u([f({type:Number})],Rt.prototype,"skidding",2);u([f({attribute:"show-delay",type:Number})],Rt.prototype,"showDelay",2);u([f({attribute:"hide-delay",type:Number})],Rt.prototype,"hideDelay",2);u([f()],Rt.prototype,"trigger",2);u([f({attribute:"without-arrow",type:Boolean,reflect:!0})],Rt.prototype,"withoutArrow",2);u([f()],Rt.prototype,"for",2);u([Et()],Rt.prototype,"anchor",2);u([st("open",{waitUntilFirstUpdate:!0})],Rt.prototype,"handleOpenChange",1);u([st("for")],Rt.prototype,"handleForChange",1);u([st(["distance","placement","skidding"])],Rt.prototype,"handleOptionsChange",1);u([st("disabled")],Rt.prototype,"handleDisabledChange",1);Rt=u([at("wa-tooltip")],Rt)});var Ed=y(()=>{Ad();Oa();ge();be();we();ve();In();zn();$n();ei();Li();Jt();It();Mt();ii();yt();ut();});var _d=y(()=>{je();Ve();ze();ce();We();He();ut();});function Om(t,e){this.v=t,this.k=e}function Td(t,e){(e==null||e>t.length)&&(e=t.length);for(var i=0,o=Array(e);i<e;i++)o[i]=t[i];return o}function Mm(t,e){var i=t==null?null:typeof Symbol<"u"&&t[Symbol.iterator]||t["@@iterator"];if(Array.isArray(t)&&(i==null||i===(typeof Symbol<"u"&&[][Symbol.iterator])||i===[]["@@iterator"]))return t;if(i!=null){var o,n,r,s,a=[],l=!0,h=!1;try{if(r=(i=i.call(t)).next,e===0){if(Object(i)!==i)return;l=!1}else for(;!(l=(o=r.call(i)).done)&&(a.push(o.value),a.length!==e);l=!0);}catch(d){h=!0,n=d}finally{try{if(!l&&(s=i.return)!=null&&(s=s.call(i),Object(s)!==s))return}finally{if(h)throw n}}return a}}function Pm(){throw new TypeError(`Invalid attempt to destructure non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`)}function Dm(t,e){return Mm(t,e)||Fm(t,e)||Pm()}function Fm(t,e){if(t){if(typeof t=="string")return Td(t,e);var i={}.toString.call(t).slice(8,-1);return i==="Object"&&t.constructor&&(i=t.constructor.name),i==="Map"||i==="Set"?Array.from(t):i==="Arguments"||/^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(i)?Td(t,e):void 0}}function Wr(t){var e,i;function o(r,s){try{var a=t[r](s),l=a.value,h=l instanceof Om;Promise.resolve(h?l.v:l).then(function(d){if(h){var p=r==="return"&&l.k?r:"next";if(!l.k||d.done)return o(p,d);d=t[p](d).value}n(!!a.done,d)},function(d){o("throw",d)})}catch(d){n(2,d)}}function n(r,s){r===2?e.reject(s):e.resolve({value:s,done:r}),(e=e.next)?o(e.key,e.arg):i=null}this._invoke=function(r,s){return new Promise(function(a,l){var h={key:r,arg:s,resolve:a,reject:l,next:null};i?i=i.next=h:(e=i=h,o(r,s))})},typeof t.return!="function"&&(this.return=void 0)}function Ct(t){return function(e){for(var i=arguments.length,o=new Array(i>1?i-1:0),n=1;n<i;n++)o[n-1]=arguments[n];return jd(t,e,o)}}function Ha(t){return function(){for(var e=arguments.length,i=new Array(e),o=0;o<e;o++)i[o]=arguments[o];return Um(t,i)}}function dt(t,e){let i=arguments.length>2&&arguments[2]!==void 0?arguments[2]:Xe;if(qm(t,null),!Xo(e))return t;let o=e.length;for(;o--;){let n=e[o];t[typeof n=="string"?i(n):n]=!0}return t}function Qm(t){let e=[];for(let i=0;i<t.length;i++)e[i]=ue(t,i)?t[i]:null;return e}function Xr(t){let e=vo(null);for(let o of Bm(t)){var i=Dm(o,2);let n=i[0],r=i[1];Xo(r)?e[n]=Qm(r):r&&typeof r=="object"&&r.constructor===Object?e[n]=Xr(r):e[n]=r}return e}function Fn(t){let e=vo(null),i=Nm(t),o=i.length;for(;o--;)e[i[o]]=t[i[o]];return e}function Jm(t){switch(typeof t){case"string":return t;case"number":return Km(t);case"boolean":return Zm(t);case"bigint":return Rd?Rd(t):"0";case"symbol":return Od?Od(t):"Symbol()";case"undefined":return Dn(t);case"function":case"object":{if(t===null)return Dn(t);let e=t,i=Ke(e,"toString");if(typeof i=="function"){let o=i(e);return typeof o=="string"?o:Dn(o)}return Dn(t)}default:return Dn(t)}}function Ke(t,e){for(;t!==null;){let o=Vd(t,e);if(o){if(o.get)return Ct(o.get);if(typeof o.value=="function")return Ct(o.value)}t=Wd(t)}function i(){return null}return i}function tf(t,e){for(;t!==null;){let i=Vd(t,e);if(i)return i.get?Ct(i.get):null;t=Wd(t)}return null}function ef(t){if(!t)return!1;try{return Nt(t,""),!0}catch{return!1}}function xf(t){let e=t.getAttributes,i=t.getChildNodes,o=t.getParentNode,n=t.getShadowRoot,r=t.removeChild,s=t.MutationObserver,a=t.readNodeType,l=t.readNodeName,h=t.isDocumentFragment,d=t.stripAttributeNode,p=t.isPatchLinkageAttribute,b=t.transformCase,w=t.isAllowedAttribute,v=t.isSafeForXml,_=t.getRemoved,m=t.createNodeIterator,C=t.sanitizeNode,T=t.runShadowNodeHooks,E=null,$=null,S=function(){return{visitedNodes:E,returnCounts:$}},k=function(){E=jr(),$=jm()},z=function(D){E=D.visitedNodes,$=D.returnCounts},M=function(D,U){let nt=arguments.length>2&&arguments[2]!==void 0?arguments[2]:!1,Z=[D];for(;Z.length>0;){let Ht=Z.pop();if(U(Ht)===!1)continue;if(nt&&a(Ht)===xt.element){let tt=n(Ht);h(tt)&&Z.push(tt)}let bt=i(Ht);if(bt)for(let tt=bt.length-1;tt>=0;--tt)Z.push(bt[tt])}},I=function(D,U){let nt=e(D);if(nt)for(let Z=nt.length-1;Z>=0;--Z){let Ht=nt[Z],bt=Ht&&Ht.name;typeof bt=="string"&&!(U&&w(bt))&&d(D,Ht,bt)}},R=function(D){M(D,U=>{a(U)===xt.element&&I(U,!0)})},N=function(D){R(D);let U=i(D);U&&Zt(Ua(U),nt=>{try{r(D,nt)}catch{}}),a(D)===xt.element&&I(D,!1)},G=function(D){let U=[];return M(D,nt=>{U.push(nt)},!0),U},W=function(D){let U=null;return s&&Zt(D,nt=>{a(nt)===xt.element&&b(l(nt))==="selectedcontent"&&(U=U||new s(()=>{}),U.observe(nt,{childList:!0}))}),U},F=function(D){Zt(D.takeRecords(),U=>{Zt(U.addedNodes,R),Zt(U.removedNodes,R)}),D.disconnect()},ot=function(D,U){let nt=jr();Zt(G(D),Z=>{a(Z)===xt.element&&Yr(nt,Z)}),Zt(U,Z=>{a(Z)===xt.element&&!Yo(nt,Z)&&I(Z,!0)})},mt=function(D,U){let nt=!1;return Zt(_(),Z=>{Z.element&&(nt=nt||Z.element===D,R(Z.element))}),ot(D,U),nt},H=function(D,U){N(D),mt(D,U)},J=8,B="the tree kept changing during in-place sanitization; refusing to return it",Ge=function(D){if(!E)return;Yr(E,D);let U=$d($,D);if(U!==void 0){if(U>=J)throw wi(B);Id($,D,U+1)}},zt=function(D){E&&(Vm(E,D),$d($,D)===void 0&&Id($,D,0))},Lo=function(D,U,nt,Z){let Ht=m(D),bt;for(;bt=Ht.nextNode();)!Yo(Z,bt)||Yo(E,bt)||(U&&T(bt),C(bt,nt))};return{saveTracking:S,startTracking:k,restoreTracking:z,markVisited:Ge,unmarkVisited:zt,neutralizeSubtree:R,neutralizePatchLinkage:function(D){v()&&M(D,U=>{let nt=a(U);if(nt===xt.processingInstruction||nt===xt.comment&&Nt(gf,U.data)){let Z=U===D?null:o(U);return Z&&(yo(_(),{element:U}),r(Z,U)),!1}if(nt===xt.element){let Z=U,Ht=b(l(U));try{Z.hasAttribute&&Z.hasAttribute("patchsrc")&&Z.removeAttribute("patchsrc"),Z.hasAttribute&&Z.hasAttribute("for")&&p("for",Ht)&&Z.removeAttribute("for")}catch{}}return!0})},collectLiveNodes:G,observeMirrorTargets:W,neutralizeMirrorCopies:F,sanitizeUnvisitedNodes:function(D,U){let nt=E,Z=null,Ht=()=>(Z||(Z=jr(),Zt(U,bt=>{Yr(Z,bt)})),Z);for(let bt=0;;bt++){let tt=G(D),pt=[D],Wt=!1;if(Zt(tt,Qe=>{a(Qe)===xt.documentFragment?yo(pt,Qe):!Wt&&!Yo(nt,Qe)&&(Wt=Yo(Ht(),Qe))}),!Wt)return;if(bt>=J)throw wi(B);Zt(pt,(Qe,Ao)=>{Lo(Qe,Ao>0,D,Ht())})}},neutralizeDiscarded:mt,failClosed:H}}function Yd(){let t=arguments.length>0&&arguments[0]!==void 0?arguments[0]:Lf(),e=A=>Yd(A);if(e.version="3.5.2",e.removed=[],!t||!t.document||t.document.nodeType!==xt.document||!t.Element)return e.isSupported=!1,e;let i=t.document,o=i,n=t.HTMLTemplateElement,r=t.Node,s=t.Element,a=t.NodeFilter,l=t.DOMParser,h=t.MutationObserver,d=t.trustedTypes,p=s.prototype,b=Ke(p,"removeChild"),w=Ke(p,"removeAttributeNode"),v=Ke(p,"nextSibling"),_=Ke(p,"closest"),m=Ke(p,"childNodes"),C=Ke(p,"parentNode"),T=Ke(p,"shadowRoot"),E=Ke(p,"attributes"),$=r&&r.prototype?Ke(r.prototype,"nodeType"):null,S=r&&r.prototype?Ke(r.prototype,"nodeName"):null,k=r&&r.prototype?Ke(r.prototype,"ownerDocument"):null,z=function(c){return $?$(c):c.nodeType},M=function(c){return S?S(c):c.nodeName},I=o.currentScript,R=I&&S&&Xe(S(I))==="script"?I:null,N=tf(p,"namespaceURI"),G=function(c){return N?N(c):c.namespaceURI},W=function(c){return z(c)===xt.element?E(c):null};if(typeof n=="function"){let A=i.createElement("template");A.content&&A.content.ownerDocument&&(i=A.content.ownerDocument)}let F,ot="",mt,H=!1,J=0,B=function(){if(J>0)throw wi('A configured TRUSTED_TYPES_POLICY callback (createHTML or createScriptURL) must not call DOMPurify.sanitize, as that causes infinite recursion. Do not pass a policy whose callbacks wrap DOMPurify as TRUSTED_TYPES_POLICY; see the "DOMPurify and Trusted Types" section of the README.')},Ge=function(c,g){B(),J++;try{return F[c](g)}finally{J--}},zt=function(c){return Ge("createHTML",c)},Lo=function(c){return Ge("createScriptURL",c)},Lt=function(c){return F&&ps?zt(c):c},D=function(){return H||(mt=Af(d,R),H=!0),mt},U=i,nt=U.implementation,Z=U.createNodeIterator,Ht=U.createDocumentFragment,bt=U.getElementsByTagName,tt=o.importNode,pt=Hd();e.isSupported=!!nt&&typeof nt.createDocument=="function";let Wt=rf,Qe=sf,Ao=af,Eo=hf,_o=df,tn=uf,vi=pf,Ri=ff,re=qd,ct=null,Ki=dt({},[...Md,...Pa,...Da,...Fa,...Pd]),kt=null,Oi=dt({},[...Dd,...Ba,...Fd,...Vr]),se=null,Vt=null,fe=null,Ot=null,At=null,Mi=!0,jt=!0,Qt=!1,Se=!0,Re=!1,Oe=!0,Le=!1,te=!1,Un=null,Hn=null,us=!1,To=!1,Wn=!1,ps=!1,fl=!0,gl=!1,bl="user-content-",ms=!0,fs=!1,Zi=null,zo=!1,Gi=null,wl=dt({},["annotation-xml","audio","colgroup","desc","foreignobject","head","iframe","math","mi","mn","mo","ms","mtext","noembed","noframes","noscript","plaintext","script","selectedcontent","style","svg","template","thead","title","video","xmp"]),vl=null,yl=dt({},["audio","video","img","source","image","track"]),xl=null,kl=dt({},["alt","class","for","id","label","name","pattern","placeholder","role","summary","title","value","style","xmlns"]),Vn="http://www.w3.org/1998/Math/MathML",jn="http://www.w3.org/2000/svg",Je="http://www.w3.org/1999/xhtml",$o=Je,Cl=null,Ju=dt({},[Vn,jn,Je],Ma),tp=Gt(dt({},["mi","mo","mn","ms","mtext"])),gs=null,ep=Gt(dt({},["annotation-xml"])),bs=null,ip=Gt(vo(null)),op=dt({},["title","style","font","a","script"]),Qi=null,np=["application/xhtml+xml","text/html"],rp="text/html",Ft=null,en=null,Yn=null,sp=i.createElement("form"),Sl=function(c){return c instanceof RegExp||c instanceof Function},Xn=function(){let c=arguments.length>0&&arguments[0]!==void 0?arguments[0]:{};(!c||typeof c!="object")&&(c={}),c=Xr(c),Qi=np.indexOf(c.PARSER_MEDIA_TYPE)===-1?rp:c.PARSER_MEDIA_TYPE,Ft=Qi==="application/xhtml+xml"?Ma:Xe,ct=ji(c,"ALLOWED_TAGS",Ki,{transform:Ft}),kt=ji(c,"ALLOWED_ATTR",Oi,{transform:Ft}),Cl=ji(c,"ALLOWED_NAMESPACES",Ju,{transform:Ma}),xl=ji(c,"ADD_URI_SAFE_ATTR",kl,{transform:Ft,base:kl}),vl=ji(c,"ADD_DATA_URI_TAGS",yl,{transform:Ft,base:yl}),Gi=ji(c,"FORBID_CONTENTS",wl,{transform:Ft}),Vt=ji(c,"FORBID_TAGS",vo(null),{transform:Ft}),fe=ji(c,"FORBID_ATTR",vo(null),{transform:Ft}),zo=ue(c,"USE_PROFILES")?c.USE_PROFILES&&typeof c.USE_PROFILES=="object"?Xr(c.USE_PROFILES):c.USE_PROFILES:!1,Mi=c.ALLOW_ARIA_ATTR!==!1,jt=c.ALLOW_DATA_ATTR!==!1,Qt=c.ALLOW_UNKNOWN_PROTOCOLS||!1,Se=c.ALLOW_SELF_CLOSE_IN_ATTR!==!1,Re=c.SAFE_FOR_TEMPLATES||!1,Oe=c.SAFE_FOR_XML!==!1,Le=c.WHOLE_DOCUMENT||!1,To=c.RETURN_DOM||!1,Wn=c.RETURN_DOM_FRAGMENT||!1,ps=c.RETURN_TRUSTED_TYPE||!1,us=c.FORCE_BODY||!1,fl=c.SANITIZE_DOM!==!1,gl=c.SANITIZE_NAMED_PROPS||!1,ms=c.KEEP_CONTENT!==!1,fs=c.IN_PLACE||!1,re=ef(c.ALLOWED_URI_REGEXP)?c.ALLOWED_URI_REGEXP:qd,$o=typeof c.NAMESPACE=="string"?c.NAMESPACE:Je,gs=qa(c,"MATHML_TEXT_INTEGRATION_POINTS",tp),bs=qa(c,"HTML_INTEGRATION_POINTS",ep);let g=qa(c,"CUSTOM_ELEMENT_HANDLING",ip);if(se=vo(null),ue(g,"tagNameCheck")&&Sl(g.tagNameCheck)&&(se.tagNameCheck=g.tagNameCheck),ue(g,"attributeNameCheck")&&Sl(g.attributeNameCheck)&&(se.attributeNameCheck=g.attributeNameCheck),ue(g,"allowCustomizedBuiltInElements")&&typeof g.allowCustomizedBuiltInElements=="boolean"&&(se.allowCustomizedBuiltInElements=g.allowCustomizedBuiltInElements),Dt(se),Re&&(jt=!1),Wn&&(To=!0),zo&&((ue(c,"ALLOWED_TAGS")||ue(c,"ALLOWED_ATTR"))&&typeof console<"u"&&typeof console.warn=="function"&&console.warn("DOMPurify: USE_PROFILES overrides ALLOWED_TAGS and ALLOWED_ATTR. Do not use these options together."),ct=dt({},Pd),kt=vo(null),zo.html===!0&&(dt(ct,Md),dt(kt,Dd)),zo.svg===!0&&(dt(ct,Pa),dt(kt,Ba),dt(kt,Vr)),zo.svgFilters===!0&&(dt(ct,Da),dt(kt,Ba),dt(kt,Vr)),zo.mathMl===!0&&(dt(ct,Fa),dt(kt,Fd),dt(kt,Vr))),Ot=null,At=null,ue(c,"ADD_TAGS")&&(typeof c.ADD_TAGS=="function"?Ot=c.ADD_TAGS:Xo(c.ADD_TAGS)&&(ct===Ki&&(ct=Fn(ct)),dt(ct,c.ADD_TAGS,Ft))),ue(c,"ADD_ATTR")&&(typeof c.ADD_ATTR=="function"?At=c.ADD_ATTR:Xo(c.ADD_ATTR)&&(kt===Oi&&(kt=Fn(kt)),dt(kt,c.ADD_ATTR,Ft))),ue(c,"ADD_FORBID_CONTENTS")&&Xo(c.ADD_FORBID_CONTENTS)&&(Gi===wl&&(Gi=Fn(Gi)),dt(Gi,c.ADD_FORBID_CONTENTS,Ft)),ms&&(ct["#text"]=!0),Le&&dt(ct,["html","head","body"]),ct.table&&(ct.tbody=!0,delete Vt.tbody),c.TRUSTED_TYPES_POLICY){if(typeof c.TRUSTED_TYPES_POLICY.createHTML!="function")throw wi('TRUSTED_TYPES_POLICY configuration option must provide a "createHTML" hook.');if(typeof c.TRUSTED_TYPES_POLICY.createScriptURL!="function")throw wi('TRUSTED_TYPES_POLICY configuration option must provide a "createScriptURL" hook.');let x=F;F=c.TRUSTED_TYPES_POLICY;try{ot=zt("")}catch(L){throw F=x,L}}else c.TRUSTED_TYPES_POLICY===null?(F=void 0,ot=""):(F===void 0&&(F=D()),F&&typeof ot=="string"&&(ot=zt("")));en=Gt(c)},Ll=dt({},[...Pa,...Da,...of]),Al=dt({},[...Fa,...nf]),ap=function(c,g,x){return g===Je?c==="svg":g===Vn?c==="svg"&&(x==="annotation-xml"||gs[x]):!!Ll[c]},lp=function(c,g,x){return g===Je?c==="math":g===jn?c==="math"&&bs[x]:!!Al[c]},cp=function(c,g,x){return g===jn&&!bs[x]||g===Vn&&!gs[x]?!1:!Al[c]&&(op[c]||!Ll[c])},hp=function(c){let g=G(c),x=Xe(M(c)),L=C(c),V=$o,X="template";return L&&z(L)===xt.element&&(V=G(L),X=Xe(M(L))),Cl[g]?g===jn?ap(x,V,X):g===Vn?lp(x,V,X):g===Je?cp(x,V,X):Qi==="application/xhtml+xml":!1},Pi=function(c){yo(e.removed,{element:c}),ee.unmarkVisited(c);let g=c?C(c):null;if(!g)throw wi("a node selected for removal could not be detached from its tree and cannot be safely returned; refusing to sanitize in place");b(g,c)},El=function(c,g,x){try{w(c,g)}catch{try{c.removeAttribute(x)}catch{}}},Io=function(c,g,x){if(!x)try{x=g.getAttributeNode(c)}catch{x=null}if(yo(e.removed,{attribute:x||null,from:g}),x)El(g,x,c);else try{g.removeAttribute(c)}catch{}if(c==="is")if(To||Wn)try{Pi(g)}catch{}else try{g.setAttribute(c,"")}catch{}},_l=function(c,g){return Oe?c==="patchsrc"?!0:c==="for"&&g!=="label"&&g!=="output":!1},ee=xf({getAttributes:E,getChildNodes:m,getParentNode:C,getShadowRoot:T,removeChild:b,MutationObserver:h,readNodeType:z,readNodeName:M,isDocumentFragment:A=>Ro(A),stripAttributeNode:El,isPatchLinkageAttribute:_l,transformCase:A=>Ft(A),isAllowedAttribute:A=>!!kt[Ft(A)],isSafeForXml:()=>Oe,getRemoved:()=>e.removed,createNodeIterator:A=>on(A),sanitizeNode(A,c){Qn(A,c)},runShadowNodeHooks(A){ui(pt.uponSanitizeShadowNode,A,null)}}),dp=function(c){let g=m(c)[0];g&&Xe(M(g))==="remove"&&Pi(g)},Tl=function(c){let g=null,x=null;if(us)c="<remove></remove>"+c;else{let X=Ym(c,yf);x=X&&X[0]}Qi==="application/xhtml+xml"&&$o===Je&&(c='<html xmlns="http://www.w3.org/1999/xhtml"><head></head><body>'+c+"</body></html>");let L=F?zt(c):c;if($o===Je)try{g=new l().parseFromString(L,Qi)}catch{}if(!g||!g.documentElement){g=nt.createDocument($o,"template",null);try{g.documentElement.innerHTML=L}catch{}}let V=g.body||g.documentElement;return us&&dp(V),c&&x&&V.insertBefore(i.createTextNode(x),V.childNodes[0]||null),$o===Je?bt.call(g,Le?"html":"body")[0]:Le?g.documentElement:V},on=function(c){let g=arguments.length>1&&arguments[1]!==void 0?arguments[1]:!1,x=k?k(c):c.ownerDocument;return Z.call(x||c,c,(g?0:a.SHOW_ELEMENT)|a.SHOW_COMMENT|a.SHOW_TEXT|a.SHOW_PROCESSING_INSTRUCTION|a.SHOW_CDATA_SECTION,null)},Kn=function(c){return c=jo(c,Wt," "),c=jo(c,Qe," "),c=jo(c,Ao," "),c},ws=function(c){var g;vs(c);let x=(g=c.querySelectorAll)===null||g===void 0?void 0:g.call(c,"template");x&&Zt(x,L=>{Ro(L.content)&&ws(L.content)})},up="table,tbody,thead,tfoot,tr,colgroup",pp="caption caption,caption col,caption colgroup,caption tbody,caption td,caption tfoot,caption th,caption thead,caption tr,td caption,td col,td colgroup,td tbody,td td,td tfoot,td th,td thead,td tr,th caption,th col,th colgroup,th tbody,th td,th tfoot,th th,th thead,th tr",mp=dt({},["caption","colgroup","col","thead","tbody","tfoot","tr","td","th","style","script","template"]),fp=function(c){var g;if(Qi==="application/xhtml+xml")return;let x=(g=c.querySelectorAll)===null||g===void 0?void 0:g.call(c,up);!x||x.length===0||Zt(x,L=>{Zt(Ua(m(L)),V=>{let X=z(V);if(!(X===xt.text?Nt(cf,V.data):X===xt.element&&!mp[Xe(M(V))]))return;let q=L;for(;q&&Xe(M(q))!=="table";)q=q===c?null:C(q);let Q=q&&q!==c?C(q):null;if(Q)try{Q.insertBefore(V,q)}catch{}})})},gp=function(c){var g;if(Qi==="application/xhtml+xml")return!1;let x=(g=c.querySelectorAll)===null||g===void 0?void 0:g.call(c,pp);if(!x||x.length===0)return!1;let L=!1;return Zt(x,V=>{if(L)return;let X=C(V),q=X&&z(X)===xt.element?_(X,"table,caption,td,th"):null;q&&Xe(M(q))!=="table"&&(L=!0)}),L},bp="{}%$<",wp="{}%>",vp=function(c,g){return de(c,"{")!==-1&&de(g,"{")!==-1||de(c,"}")!==-1&&de(g,"}")!==-1||de(c,"$")!==-1&&de(g,"{")!==-1||de(c,"<")!==-1&&de(g,"%")!==-1||de(c,"%")!==-1&&de(g,">")!==-1},vs=function(c){fp(c),c.normalize();let g=on(c,!0),x=null,L=[],V="",X="",q=g.nextNode();for(;q;){let Q=q.data;if(Nt(Nd,Q)&&(Q=jo(Q,Nd,""),q.data=Q),Nt(Bd,Q)&&(Q=Kn(Q),q.data=Q),Q&&z(q)===xt.text){let Di=Q[0],Ji=Q.slice(-1);if(de(bp,Ji)!==-1&&(V+=Ji,yo(L,q)),de(wp,Di)!==-1&&(X+=Di),x){let Ae=x.data,yi=Ae[Ae.length-1]+Q[0];Nt(Bd,yi)&&(x.data=Kn(Ae+Q[0]))}x=q}q=g.nextNode()}vp(V,X)&&gp(c)&&Zt(L,Q=>{Q.data=jo(Q.data,lf,"")})},Zn=function(c){let g=S?S(c):null;return typeof g!="string"||Ft(g)!=="form"?!1:typeof c.nodeName!="string"||typeof c.textContent!="string"||typeof c.removeChild!="function"||c.attributes!==E(c)||typeof c.removeAttribute!="function"||typeof c.removeAttributeNode!="function"||typeof c.getAttributeNode!="function"||typeof c.setAttribute!="function"||typeof c.namespaceURI!="string"||typeof c.insertBefore!="function"||typeof c.hasChildNodes!="function"||c.nodeType!==$(c)||c.childNodes!==m(c)},zl=function(c){if(!$||typeof c!="object"||c===null)return null;try{let g=$(c);return typeof g=="number"?g:null}catch{return null}},Ro=function(c){return zl(c)===xt.documentFragment},Oo=function(c){return zl(c)!==null};function ui(A,c,g){A.length!==0&&Zt(A,x=>{x.call(e,c,g,en)})}let yp=function(c,g){let x=!!Sf[g],L=!!kf[g];return!x&&!L&&!Cf[g]||G(c)!==Je?!1:x?c.hasChildNodes():Oo(c.firstElementChild)?!0:L&&typeof c.textContent=="string"&&Nt(Na,c.textContent)},xp=function(c,g,x,L){return!!(Oe&&x===xt.element&&!(g==="body"&&C(c)===L)&&c.hasChildNodes()&&!Oo(c.firstElementChild)&&Nt(Na,c.textContent)&&Nt(Na,c.innerHTML)||Oe&&x===xt.element&&yp(c,g)||x===xt.processingInstruction||Oe&&x===xt.comment&&Nt(bf,c.data))},Gn=function(c,g){if(c instanceof RegExp)return Nt(c,g);if(c instanceof Function){for(var x=arguments.length,L=new Array(x>2?x-2:0),V=2;V<x;V++)L[V-2]=arguments[V];return!!c(g,...L)}return!1},kp=function(c,g,x){if(!Vt[g]&&Rl(g)&&Gn(se.tagNameCheck,g))return!1;if(ms&&!Gi[g]&&!Gi[Xe(g)]){let L=C(c),V=m(c);if(V&&L&&c!==x){let X=V.length;for(let q=X-1;q>=0;--q)L.insertBefore(V[q],v(c))}}return Pi(c),!0},$l=function(c,g,x,L){return c.length===0?g:g===x||g===L?Fn(g):g},nn=function(c,g){return c===g||C(c)!==null?!1:(fs&&ee.neutralizeSubtree(c),ee.unmarkVisited(c),!0)},Cp=function(c,g){if(ee.markVisited(c),ui(pt.beforeSanitizeElements,c,null),nn(c,g))return!0;if(Zn(c))return Pi(c),!0;let x=Ft(M(c)),L=z(c);if(ct=$l(pt.uponSanitizeElement,ct,Ki,Un),ui(pt.uponSanitizeElement,c,{tagName:x,allowedTags:ct}),nn(c,g))return!0;if(xp(c,x,L,g))return Pi(c),!0;if((Vt[x]||!ct[x]&&!(Ot&&Ot(x)))&&kp(c,x,g))return!0;if(L===xt.element&&!hp(c)||(x==="noscript"||x==="noembed"||x==="noframes")&&Nt(wf,c.innerHTML))return Pi(c),!0;if(Re&&L===xt.text){let V=c.textContent,X=Kn(V);V!==X&&(yo(e.removed,{element:c.cloneNode()}),c.textContent=X)}return ui(pt.afterSanitizeElements,c,null),nn(c,g)},Il=function(c,g,x){if(fe[g]||_l(g,c)||fl&&(g==="id"||g==="name")&&(x in i||x in sp))return!1;if(jt&&Nt(Eo,g)||Mi&&Nt(_o,g))return!0;if(!(kt[g]||At&&At(g,c)))return Rl(c)&&Gn(se.tagNameCheck,c)&&Gn(se.attributeNameCheck,g,c)||g==="is"&&se.allowCustomizedBuiltInElements&&Gn(se.tagNameCheck,x);if(xl[g])return!0;let L=jo(x,vi,"");return Nt(re,L)||(g==="src"||g==="xlink:href"||g==="href")&&c!=="script"&&de(x,"data:")===0&&vl[c]||Qt&&!Nt(tn,L)?!0:!x},Sp=dt({},["annotation-xml","color-profile","font-face","font-face-format","font-face-name","font-face-src","font-face-uri","missing-glyph"]),Rl=function(c){return!Sp[Xe(c)]&&Nt(Ri,c)},Lp=function(c,g,x,L){if(F&&typeof d=="object"&&typeof d.getAttributeType=="function"&&!x)switch(d.getAttributeType(c,g)){case"TrustedHTML":return zt(L);case"TrustedScriptURL":return Lo(L)}return L},Ap=function(c,g,x,L){try{return x?c.setAttributeNS(x,g,L):c.setAttribute(g,L),Zn(c)?(Pi(c),!1):!0}catch{return Io(g,c),!1}},Ol=function(c,g){return Oe&&Nt(vf,g)?!0:Xe(c)==="attributename"&&de(g,"href")!==-1},Ep=function(c,g){if(ui(pt.beforeSanitizeAttributes,c,null),nn(c,g))return;let x=W(c);if(!x||Zn(c))return;kt=$l(pt.uponSanitizeAttribute,kt,Oi,Hn);let L={attrName:"",attrValue:"",keepAttr:!0,allowedAttributes:kt,forceKeepAttr:void 0},V=x.length,X=Ft(M(c));for(;V--;){let q=x[V];if(!q)continue;let Q=q.name,Di=q.namespaceURI,Ji=q.value,Ae=Ft(Q),yi=Ji,vt=Q==="value"?yi:Xm(yi),Fi=!1;if(L.attrName=Ae,L.attrValue=vt,L.keepAttr=!0,L.forceKeepAttr=void 0,ui(pt.uponSanitizeAttribute,c,L),vt=L.attrValue,gl&&(Ae==="id"||Ae==="name")&&de(vt,bl)!==0&&(Io(Q,c,q),vt=bl+vt,Fi=!0),Ol(Q,vt)){Io(Q,c,q);continue}if(!L.forceKeepAttr){if(!L.keepAttr){Io(Q,c,q);continue}if(!Se&&Nt(Ud,vt)){Io(Q,c,q);continue}if(Re&&(vt=Kn(vt)),!Il(X,Ae,vt)){Io(Q,c,q);continue}vt=Lp(X,Ae,Di,vt),vt!==yi&&Ap(c,Q,Di,vt)&&Fi&&zd(e.removed)}}ui(pt.afterSanitizeAttributes,c,null),nn(c,g)},Qn=function(c,g){Cp(c,g),Ep(c,g),Ro(c.content)&&ys(c.content)},Ml=function(c){var g;if(!ct.selectedcontent&&!Ot)return;let x=(g=c.querySelectorAll)===null||g===void 0?void 0:g.call(c,"selectedcontent");!x||x.length===0||Zt(Ua(x),L=>{let V=on(L),X=V.nextNode();for(;X=V.nextNode();)Qn(X,L)})},Pl=function(c){return Zi!==null&&Yo(Zi,c)},ys=function(c){Zi&&Yr(Zi,c);let g=null,x=on(c);for(ui(pt.beforeSanitizeShadowDOM,c,null);g=x.nextNode();)if(ui(pt.uponSanitizeShadowNode,g,null),Qn(g,c),z(g)===xt.element){let L=T(g);Ro(L)&&!Pl(L)&&(xs(L),ys(L))}Ml(c),Re&&vs(c),ui(pt.afterSanitizeShadowDOM,c,null)},xs=function(c){let g=[{node:c,shadow:null}];for(;g.length>0;){let x=g.pop();if(x.shadow){Pl(x.shadow)||ys(x.shadow);continue}let L=x.node,V=z(L)===xt.element,X=m(L);if(X)for(let q=X.length-1;q>=0;--q)g.push({node:X[q],shadow:null});if(V){let q=S?S(L):null;if(typeof q=="string"&&Ft(q)==="template"){let Q=L.content;Ro(Q)&&g.push({node:Q,shadow:null})}}if(V){let q=T(L);Ro(q)&&g.push({node:null,shadow:q},{node:q,shadow:null})}}},_p=function(c){let g=arguments.length>1&&arguments[1]!==void 0?arguments[1]:{},x=null,L=null,V=null,X=null;if(c||(c=""),typeof c!="string"&&!Oo(c)&&(c=Jm(c),typeof c!="string"))throw wi("dirty is not a string, aborting");if(!e.isSupported)return c;te?(ct=Un,kt=Hn):Xn(g),Yn=en,e.removed=[];let q=fs&&typeof c!="string"&&Oo(c),Q=[],Di=ee.saveTracking();if(Zi=Oo(c)?jr():null,q){ee.neutralizePatchLinkage(c),Q=ee.collectLiveNodes(c);let vt=M(c);if(typeof vt=="string"){let Fi=Ft(vt);if(!ct[Fi]||Vt[Fi])throw ee.failClosed(c,Q),wi("root node is forbidden and cannot be sanitized in-place")}if(Zn(c))throw ee.failClosed(c,Q),wi("root node is clobbered and cannot be sanitized in-place");ee.startTracking()}else if(Oo(c)){x=Tl("<!---->");let vt=x.ownerDocument;L=vt.importNode(c,!0);let Fi=L.nodeType===xt.element&&G(L)===Je;Fi&&vt.body&&L.nodeName==="BODY"?(vt.documentElement.replaceChild(L,vt.body),x=L):Fi&&L.nodeName==="HTML"?(vt.replaceChild(L,vt.documentElement),x=L):x.appendChild(L),xs(x)}else{if(!To&&!Re&&!Le&&c.indexOf("<")===-1)return Lt(c);if(x=Tl(c),!x)return To?null:ps?ot:""}let Ji=q?c:x,Ae=null;try{q&&(Ae=ee.observeMirrorTargets(Q),xs(c));let vt=on(Ji);for(;V=vt.nextNode();)Qn(V,Ji);q?ee.sanitizeUnvisitedNodes(c,Q):Ml(x)}catch(vt){throw q&&ee.failClosed(c,Q),vt}finally{Ae&&ee.neutralizeMirrorCopies(Ae),ee.restoreTracking(Di)}if(q){if(ee.neutralizeDiscarded(c,Q))throw wi("a node selected for removal could not be safely returned; refusing to sanitize in place");return Re&&ws(c),c}if(To){if(Re&&ws(x),Wn)for(X=Ht.call(x.ownerDocument);x.firstChild;)X.appendChild(x.firstChild);else X=x;return(kt.shadowroot||kt.shadowrootmode)&&(X=tt.call(o,X,!0)),X}Re&&vs(x);let yi=Le?x.outerHTML:x.innerHTML;return Le&&ct["!doctype"]&&x.ownerDocument&&x.ownerDocument.doctype&&x.ownerDocument.doctype.name&&Nt(mf,x.ownerDocument.doctype.name)&&(yi="<!DOCTYPE "+x.ownerDocument.doctype.name+`>
`+yi),Lt(yi)};return e.sanitize=function(A){let c=arguments.length>1&&arguments[1]!==void 0?arguments[1]:{},g=Yn,x=ct,L=kt,V=e.removed,X=Zi;Yn=null;try{return _p(A,c)}finally{Yn=g,Zi=X,g&&(te||Xn(g),ct=x,kt=L,e.removed=V)}},e.setConfig=function(){let A=arguments.length>0&&arguments[0]!==void 0?arguments[0]:{};Xn(A),te=!0,Un=ct,Hn=kt},e.clearConfig=function(){en=null,te=!1,Un=null,Hn=null,F=mt,ot=""},e.isValidAttribute=function(A,c,g){en||Xn({});let x=Ft(A),L=Ft(c);return typeof g=="string"&&(Ol(c,g)||!Se&&Nt(Ud,g))?!1:Il(x,L,g)},e.addHook=function(A,c){typeof c=="function"&&ue(pt,A)&&yo(pt[A],c)},e.removeHook=function(A,c){if(ue(pt,A)){if(c!==void 0){let g=Hm(pt[A],c);return g===-1?void 0:Wm(pt[A],g,1)[0]}return zd(pt[A])}},e.removeHooks=function(A){ue(pt,A)&&(pt[A]=[])},e.removeAllHooks=function(){pt=Hd()},e}var Bm,Nm,qm,Wd,Vd,Gt,Dt,vo,jd,Um,xt,Zt,Hm,zd,yo,Ua,Wm,Xo,jr,Yr,Yo,Vm,jm,$d,Id,Xe,Ma,Ym,jo,de,Xm,Km,Zm,Rd,Od,ue,Dn,Gm,Nt,wi,Md,Pa,Da,of,Fa,nf,Pd,Dd,Ba,Fd,Vr,rf,sf,af,Bd,lf,cf,Nd,hf,df,qd,uf,pf,mf,ff,Na,gf,bf,wf,Ud,vf,yf,kf,Cf,Sf,Lf,Af,Hd,ji,qa,Xd,Kd=y(()=>{Wr.prototype[typeof Symbol=="function"&&Symbol.asyncIterator||"@@asyncIterator"]=function(){return this},Wr.prototype.next=function(t){return this._invoke("next",t)},Wr.prototype.throw=function(t){return this._invoke("throw",t)},Wr.prototype.return=function(t){return this._invoke("return",t)};Bm=Object.entries,Nm=Object.keys,qm=Object.setPrototypeOf,Wd=Object.getPrototypeOf,Vd=Object.getOwnPropertyDescriptor,Gt=Object.freeze,Dt=Object.seal,vo=Object.create,jd=Reflect.apply,Um=Reflect.construct,xt={element:1,text:3,processingInstruction:7,comment:8,document:9,documentFragment:11},Zt=Ct(Array.prototype.forEach),Hm=Ct(Array.prototype.lastIndexOf),zd=Ct(Array.prototype.pop),yo=Ct(Array.prototype.push),Ua=Ct(Array.prototype.slice),Wm=Ct(Array.prototype.splice),Xo=Array.isArray,jr=Ha(Set),Yr=Ct(Set.prototype.add),Yo=Ct(Set.prototype.has),Vm=Ct(Set.prototype.delete),jm=Ha(Map),$d=Ct(Map.prototype.get),Id=Ct(Map.prototype.set),Xe=Ct(String.prototype.toLowerCase),Ma=Ct(String.prototype.toString),Ym=Ct(String.prototype.match),jo=Ct(String.prototype.replace),de=Ct(String.prototype.indexOf),Xm=Ct(String.prototype.trim),Km=Ct(Number.prototype.toString),Zm=Ct(Boolean.prototype.toString),Rd=typeof BigInt>"u"?null:Ct(BigInt.prototype.toString),Od=typeof Symbol>"u"?null:Ct(Symbol.prototype.toString),ue=Ct(Object.prototype.hasOwnProperty),Dn=Ct(Object.prototype.toString),Gm=RegExp.prototype.test,Nt=function(e,i){return e instanceof RegExp&&(e.lastIndex=0),jd(Gm,e,[i])},wi=Ha(TypeError);Md=Gt(["a","abbr","acronym","address","area","article","aside","audio","b","bdi","bdo","big","blink","blockquote","body","br","button","canvas","caption","center","cite","code","col","colgroup","content","data","datalist","dd","decorator","del","details","dfn","dialog","dir","div","dl","dt","element","em","fieldset","figcaption","figure","font","footer","form","h1","h2","h3","h4","h5","h6","head","header","hgroup","hr","html","i","img","input","ins","kbd","label","legend","li","main","map","mark","marquee","menu","menuitem","meter","nav","nobr","ol","optgroup","option","output","p","picture","pre","progress","q","rp","rt","ruby","s","samp","search","section","select","shadow","slot","small","source","spacer","span","strike","strong","style","sub","summary","sup","table","tbody","td","template","textarea","tfoot","th","thead","time","tr","track","tt","u","ul","var","video","wbr"]),Pa=Gt(["svg","a","altglyph","altglyphdef","altglyphitem","animatecolor","animatemotion","animatetransform","circle","clippath","defs","desc","ellipse","filter","font","g","glyph","glyphref","hkern","image","line","lineargradient","marker","mask","metadata","mpath","path","pattern","polygon","polyline","radialgradient","rect","stop","style","switch","symbol","text","textpath","title","tref","tspan","view","vkern"]),Da=Gt(["feBlend","feColorMatrix","feComponentTransfer","feComposite","feConvolveMatrix","feDiffuseLighting","feDisplacementMap","feDistantLight","feDropShadow","feFlood","feFuncA","feFuncB","feFuncG","feFuncR","feGaussianBlur","feImage","feMerge","feMergeNode","feMorphology","feOffset","fePointLight","feSpecularLighting","feSpotLight","feTile","feTurbulence"]),of=Gt(["animate","color-profile","cursor","discard","font-face","font-face-format","font-face-name","font-face-src","font-face-uri","foreignobject","hatch","hatchpath","mesh","meshgradient","meshpatch","meshrow","missing-glyph","script","set","solidcolor","unknown","use"]),Fa=Gt(["math","menclose","merror","mfenced","mfrac","mglyph","mi","mlabeledtr","mmultiscripts","mn","mo","mover","mpadded","mphantom","mroot","mrow","ms","mspace","msqrt","mstyle","msub","msup","msubsup","mtable","mtd","mtext","mtr","munder","munderover","mprescripts"]),nf=Gt(["maction","maligngroup","malignmark","mlongdiv","mscarries","mscarry","msgroup","mstack","msline","msrow","semantics","annotation","annotation-xml","none"]),Pd=Gt(["#text"]),Dd=Gt(["accept","action","align","alt","autocapitalize","autocomplete","autopictureinpicture","autoplay","background","bgcolor","border","capture","cellpadding","cellspacing","checked","cite","class","clear","color","cols","colspan","command","commandfor","controls","controlslist","coords","crossorigin","datetime","decoding","default","dir","disabled","disablepictureinpicture","disableremoteplayback","download","draggable","enctype","enterkeyhint","exportparts","face","for","headers","height","hidden","high","href","hreflang","id","inert","inputmode","integrity","ismap","kind","label","lang","list","loading","loop","low","max","maxlength","media","method","min","minlength","multiple","muted","name","nonce","noshade","novalidate","nowrap","open","optimum","part","pattern","placeholder","playsinline","popover","popovertarget","popovertargetaction","poster","preload","pubdate","radiogroup","readonly","rel","required","rev","reversed","role","rows","rowspan","spellcheck","scope","selected","shape","size","sizes","slot","span","srclang","start","src","srcset","step","style","summary","tabindex","title","translate","type","usemap","valign","value","width","wrap","xmlns"]),Ba=Gt(["accent-height","accumulate","additive","alignment-baseline","amplitude","ascent","attributename","attributetype","azimuth","basefrequency","baseline-shift","begin","bias","by","class","clip","clippathunits","clip-path","clip-rule","color","color-interpolation","color-interpolation-filters","color-profile","color-rendering","cx","cy","d","dx","dy","diffuseconstant","direction","display","divisor","dominant-baseline","dur","edgemode","elevation","end","exponent","fill","fill-opacity","fill-rule","filter","filterunits","flood-color","flood-opacity","font-family","font-size","font-size-adjust","font-stretch","font-style","font-variant","font-weight","fx","fy","g1","g2","glyph-name","glyphref","gradientunits","gradienttransform","height","href","id","image-rendering","in","in2","intercept","k","k1","k2","k3","k4","kerning","keypoints","keysplines","keytimes","lang","lengthadjust","letter-spacing","kernelmatrix","kernelunitlength","lighting-color","local","marker-end","marker-mid","marker-start","markerheight","markerunits","markerwidth","maskcontentunits","maskunits","max","mask","mask-type","media","method","mode","min","name","numoctaves","offset","operator","opacity","order","orient","orientation","origin","overflow","paint-order","path","pathlength","patterncontentunits","patterntransform","patternunits","pointer-events","points","preservealpha","preserveaspectratio","primitiveunits","r","rx","ry","radius","refx","refy","repeatcount","repeatdur","restart","result","rotate","scale","seed","shape-rendering","slope","specularconstant","specularexponent","spreadmethod","startoffset","stddeviation","stitchtiles","stop-color","stop-opacity","stroke-dasharray","stroke-dashoffset","stroke-linecap","stroke-linejoin","stroke-miterlimit","stroke-opacity","stroke","stroke-width","style","surfacescale","systemlanguage","tabindex","tablevalues","targetx","targety","transform","transform-origin","text-anchor","text-decoration","text-orientation","text-rendering","textlength","type","u1","u2","unicode","values","vector-effect","viewbox","visibility","version","vert-adv-y","vert-origin-x","vert-origin-y","width","word-spacing","wrap","writing-mode","xchannelselector","ychannelselector","x","x1","x2","xmlns","y","y1","y2","z","zoomandpan"]),Fd=Gt(["accent","accentunder","align","bevelled","close","columnalign","columnlines","columnspacing","columnspan","denomalign","depth","dir","display","displaystyle","encoding","fence","frame","height","href","id","largeop","length","linethickness","lquote","lspace","mathbackground","mathcolor","mathsize","mathvariant","maxsize","minsize","movablelimits","notation","numalign","open","rowalign","rowlines","rowspacing","rowspan","rspace","rquote","scriptlevel","scriptminsize","scriptsizemultiplier","selection","separator","separators","stretchy","subscriptshift","supscriptshift","symmetric","voffset","width","xmlns"]),Vr=Gt(["xlink:href","xml:id","xlink:title","xml:space","xmlns:xlink"]),rf=Dt(/{{[\w\W]*|^[\w\W]*}}/g),sf=Dt(/<%[\w\W]*|^[\w\W]*%>/g),af=Dt(/\${[\w\W]*/g),Bd=Dt(/{{|}}|\${|<%|%>/),lf=Dt(/[{}%$<]+$/g),cf=Dt(/[^\t\n\f\r ]/),Nd=Dt(/\u0000/g),hf=Dt(/^data-[\-\w.\u00B7-\uFFFF]+$/),df=Dt(/^aria-[\-\w]+$/),qd=Dt(/^(?:(?:(?:f|ht)tps?|mailto|tel|callto|sms|cid|xmpp|matrix):|[^a-z]|[a-z+.\-]+(?:[^a-z+.\-:]|$))/i),uf=Dt(/^(?:\w+script|data):/i),pf=Dt(/[\u0000-\u0020\u00A0\u1680\u180E\u2000-\u2029\u205F\u3000]/g),mf=Dt(/^html$/i),ff=Dt(/^[a-z][.\w]*(-[.\w]+)+$/i),Na=Dt(/<[/\w!]/g),gf=Dt(/<[/\w]/g),bf=Dt(/<[/\w]|^-?>|--!?>|<!-$/g),wf=Dt(/<\/no(script|embed|frames)/i),Ud=Dt(/\/>/i),vf=Dt(/((--!?|])>)|<\/(style|script|title|xmp|textarea|noscript|iframe|noembed|noframes)/i),yf=Dt(/^[\r\n\t ]+/);kf=Gt(dt({},["style","script","xmp","iframe","noembed","noframes","plaintext","noscript"])),Cf=Gt(dt({},["textarea","title"])),Sf=Gt(dt({},["area","base","basefont","bgsound","br","col","embed","frame","hr","img","input","keygen","link","meta","param","source","track","wbr"])),Lf=function(){return typeof window>"u"?null:window},Af=function(e,i){if(typeof e!="object"||typeof e.createPolicy!="function")return null;let o=null,n="data-tt-policy-suffix";i&&i.hasAttribute(n)&&(o=i.getAttribute(n));let r="dompurify"+(o?"#"+o:"");try{return e.createPolicy(r,{createHTML(s){return s},createScriptURL(s){return s}})}catch{return console.warn("TrustedTypes policy "+r+" could not be created."),null}},Hd=function(){return{afterSanitizeAttributes:[],afterSanitizeElements:[],afterSanitizeShadowDOM:[],beforeSanitizeAttributes:[],beforeSanitizeElements:[],beforeSanitizeShadowDOM:[],uponSanitizeAttribute:[],uponSanitizeElement:[],uponSanitizeShadowNode:[]}},ji=function(e,i,o,n){return ue(e,i)&&Xo(e[i])?dt(n.base?Fn(n.base):{},e[i],n.transform):o},qa=function(e,i,o){let n=ue(e,i)?e[i]:void 0;return n&&typeof n=="object"?Xr(n):o};Xd=Yd()});function Ja(){return{async:!1,breaks:!1,extensions:null,gfm:!0,hooks:null,pedantic:!1,renderer:null,silent:!1,tokenizer:null,walkTokens:null}}function xu(t){$i=t}function xo(t){let e=[];return i=>{let o=Math.max(0,Math.min(3,i-1)),n=e[o];return n||(n=t(o),e[o]=n),n}}function O(t,e=""){let i=typeof t=="string"?t:t.source,o={replace:(n,r)=>{let s=typeof r=="string"?r:r.source;return s=s.replace(ku,"$1"),i=i.replace(n,s),o},getRegex:()=>new RegExp(i,e)};return o}function Nf(t){return t===$u?zu:t}function Bu(t){return O(/^(?:emailHead[^a-zA-Z0-9](?=emailProtocol)|(`+|~+|[^`~])(?:(?=[`~])|(?= {2,}\n)|emailAhead[\s\S]*?(?:(?=[\\<!\[`*~_]|\b_|protocolStart(?:protocol):\/\/|wwwStart|$)|[^ ](?= {2,}\n)|[^a-zA-Z0-9](?=emailProtocol)emailTail)))/).replace("emailHead",t?/[A-Za-z0-9.+-]+(?=@)|/:"").replace("emailAhead",t?/(?=[a-zA-Z0-9.!#$%&'*+\/=?_`{\|}~-]+@)|/:"").replace("emailTail",t?/|[^a-zA-Z0-9.!#$%&'*+\/=?_`{\|}~-](?=[a-zA-Z0-9.!#$%&'*+\/=?_`{\|}~-]+@)/:"").replace("protocolStart",Xa?"(?<![a-zA-Z])":"").replace("protocol",sl).replace(/emailProtocol/g,/(?:mailto|xmpp):/).replace("wwwStart",Xa?"(?<![^\\s*_~(])www\\.":"www\\.").getRegex()}function Nu(t){return O(t).replace(/\{2,\}/g,"*").getRegex()}function D2(t){if(t.url===qn.url){if(t.text===qn.text)return Ka;if(t.text===qu.text)return P2}}function pe(t,e){if(e){if(it.escapeTest.test(t))return t.replace(it.escapeReplace,Qd)}else if(it.escapeTestNoEncode.test(t))return t.replace(it.escapeReplaceNoEncode,Qd);return t}function B2(t){return it.numericCharacterReference.test(t)?t.replace(it.numericCharacterReferenceOrAmpersand,(e,i,o)=>{if(i===void 0&&o===void 0)return"&amp;";let n=i===void 0?Number.parseInt(o,16):Number.parseInt(i,10);return n===0||n>1114111||n>=55296&&n<=57343?"\uFFFD":n===38?"&amp;":String.fromCodePoint(n)}):t}function Jd(t){if(it.unchangedUrl.test(t))return t;try{t=encodeURI(t).replace(it.percentDecode,"%")}catch{return null}return t}function N2(t){let e=[],i=0;for(let o=t.indexOf("|");o!==-1;o=t.indexOf("|",o+1)){let n=o;for(;n>i&&t[n-1]==="\\";)n--;(o-n)%2||(e.push(t.slice(i,o)),i=o+1)}return e.push(t.slice(i)),e}function Za(t,e){let i=t.includes("\\|"),o=i?N2(t):t.split("|");if(it.tableContent.test(o[0])||o.shift(),o.length>0&&!it.tableContent.test(o[o.length-1])&&o.pop(),e)for(o.length>e&&(o.length=e);o.length<e;)o.push("");for(let n=0;n<o.length;n++){let r=o[n],s=r.search(it.tableContent);if(s===-1){o[n]="";continue}let a=r.length;for(;!it.tableContent.test(r[a-1]);)a--;let l=r.slice(s,a);o[n]=i?l.replace(it.slashPipe,"|"):l}return o}function di(t,e){let i=t.length;for(;i>0&&t[i-1]===e;)i--;return t.slice(0,i)}function Ko(t){let e=t.length;for(;e>0;){let i=t.charCodeAt(e-1);if(i!==32&&i!==9&&i!==10)break;e--}return t.slice(0,e)}function tu(t){let e=t.length;for(;e>0;){let o=t.charCodeAt(e-1);if(o!==32&&o!==9&&o!==10)break;e--}let i=t.indexOf(`
`,e);return i===-1?t:e===0?"":t.indexOf(`
`,i+1)===-1?t:t.slice(0,i)}function ns(t,e=!1){let i=e?it.multipleSpaceGlobal:it.multipleSpaceTabGlobal,o=t.trim().replace(i," ").toLowerCase();return o.includes("\u0131")?o.split("\u0131").map(n=>n.toUpperCase().toLowerCase()).join("\u0131"):o.toUpperCase().toLowerCase()}function eu(t,e){if(t.indexOf(e[0])===-1&&t.indexOf(e[1])===-1)return-1;let i=0;for(let o=0;o<t.length;o++)if(t[o]==="\\")o++;else if(t[o]===e[0])i++;else if(t[o]===e[1]&&(i--,i<0))return o;return i>0?-2:-1}function U2(t){return t>=48&&t<=57||t>=65&&t<=90||t>=97&&t<=122}function iu(t,e,i,o){let n=0;for(let r=0;r<e;r++)t[r]===i?n--:t[r]===o&&n++;return n}function H2(t){let e=t.length,i,o;for(;e>0;){let n=t[e-1];if(n===")"){if(i??=iu(t,e,"(",")"),i<=0)break;i--,e--}else if(n==="]"){if(o??=iu(t,e,"[","]"),o<=0)break;o--,e--}else if(n===";"){let r=e-2;for(;r>=0&&U2(t.charCodeAt(r));)r--;e=r>=0&&r<e-2&&t[r]==="&"?r:e-1}else if(q2.includes(n))e--;else break}return e}function hl(t){let e={"*":-1,_:-1},i=-1,o=t.length;for(let n=0;n<o;n++){let r=t[n];if(r!=="*"&&r!=="_"&&r!=="~")continue;let s=n===0?`
`:t[n-1],a=n+1;for(;a<o&&t[a]===r;)a++;s!==" "&&s!=="	"&&s!==`
`&&s!=="\r"&&s!=="\f"&&(r==="~"?i=n:e[r]=n),n=a-1}return{maskedSrc:t,lastPossibleEmStrongCloserIndex:e,lastPossibleDelCloserIndex:i}}function ou(t){let e={"*":[],_:[]},i={"*":[],_:[]},o=t.length;for(let r=0;r<o;r++){let s=t[r];if(s!=="*"&&s!=="_")continue;let a=r===0?`
`:t[r-1],l=r+1;for(;l<o&&t[l]===s;)l++;a!==" "&&a!=="	"&&a!==`
`&&a!=="\r"&&a!=="\f"&&(e[s].push(r),i[s].push(l-r)),r=l-1}let n={"*":[],_:[]};for(let r of["*","_"]){let s=i[r],a=new Array(s.length),l=0;for(let h=s.length-1;h>=0;h--)l+=s[h],a[h]=l;n[r]=a}return{closerRunStarts:e,closerCharSuffix:n}}function W2(t,e,i,o){let n=e===void 0?{}:hl(e);i&&(n.tag=i),o&&(n.code=o,cl++);let r=zi.get(t);r?r.push(n):zi.set(t,[n])}function V2(t){let e=zi.get(t);e&&(e.pop()?.code&&cl--,e.length===0&&zi.delete(t))}function Uu(t,e,i){let o=zi.get(t)?.at(-1);return o?.maskedSrc===e?o.lastPossibleEmStrongCloserIndex[i]:hl(e).lastPossibleEmStrongCloserIndex[i]}function j2(t,e,i,o){let n=zi.get(t)?.at(-1),r;n&&n.maskedSrc===e?(n.closerRunIndex||(n.closerRunIndex=ou(e)),r=n.closerRunIndex):r=ou(e);let s=r.closerRunStarts[i],a=0,l=s.length;for(;a<l;){let h=a+l>>>1;s[h]<o?a=h+1:l=h}return a<s.length?r.closerCharSuffix[i][a]:0}function Hu(t,e){let i=zi.get(t)?.at(-1);return i?.maskedSrc===e?i.lastPossibleDelCloserIndex:hl(e).lastPossibleDelCloserIndex}function Wu(t,e){let i=zi.get(t)?.at(-1)?.tag;return i&&i.currentSrc===e?i:void 0}function dl(t,e){let i=t.lastGt??=t.src.lastIndexOf(">");if(i<=e)return!1;let o=t.src,n=o.charCodeAt(e+1);return n===63?(t.lastPiEnd??=o.lastIndexOf("?>"))>=e+2:n===33?o.charCodeAt(e+2)===45&&o.charCodeAt(e+3)===45?(t.lastCommentEnd??=o.lastIndexOf("-->"))>=e+2:o.startsWith("<![CDATA[",e)?(t.lastCdataEnd??=o.lastIndexOf("]]>"))>=e+9:i>=e+3:!0}function Y2(t,e){if(cl===0)return;let i=zi.get(t)?.at(-1)?.code;return i&&i.currentSrc===e?i:void 0}function ul(t,e){let i=e;for(;t.charCodeAt(i)===96;)i++;return i-e}function Vu(t,e,i){for(;(e=t.indexOf("`",e))!==-1;){let o=ul(t,e);if(o===i)return e;e+=o}return-1}function rs(t,e=0){let i=e,o="";for(let n of t)if(n==="	"){let r=4-i%4;o+=" ".repeat(r),i+=r}else o+=n,i++;return o}function ju(t,e,i){let o=i.blockquoteFenceClose.exec(t)?.[1];return o&&o[0]===e[0]&&o.length>=e.length}function X2(t,e){let i=0,o=0;for(;t[o]===" "||t[o]==="	";){let n=t[o]==="	"?4-i%4:1;if(i+n>e)return i<e?" ".repeat(i+n-e)+t.slice(o+1):t.slice(o);i+=n,o++}return t.slice(o)}function K2(t){let e="",i=0;for(let o=0;o<t.length;o++){let n=t[o],r="",s=0,a=0,l=0,h=0,d=0;for(;d<n.length&&l<h+4;d++)if(n[d]===" "||n[d]==="	")l+=n[d]===" "?1:4-l%4;else if(n[d]===">"&&(!e||s<i))r+=" ".repeat(l-r.length)+">",l++,s++,a=d+1,h=l+ +(n[a]===" "||n[a]==="	");else break;s!==i&&(e="");let p=s?r+" ".repeat(l-r.length)+n.slice(d):n,b=p.slice(h);if(e){if(!ju(b,e,it)){n[a]==="	"&&r.length%4!==3&&(r+=" ".repeat(4-r.length%4),a++),t[o]=r+n.slice(a);continue}e=""}else{if(it.blockquoteListItemStart.test(b))break;e=it.blockquoteFenceOpen.exec(b)?.[1]??"",i=s}t[o]=p}}function Ku(t,e,i,o){if(i===Xu){let r=ul(t,e);if(!o.has(r)){let s=Vu(t,e+r,r);if(s!==-1)return s+r-1;o.add(r)}return e+r-1}let n=i.exec(t.slice(e));return n?e+n[0].length-1:e}function Z2(t,e){if(!t.includes("\\")||!t.includes("\\[")&&!t.includes("\\]"))return t;let i="",o=0,n;for(let r=0;r<t.length;r++){if(t[r]==="\\"&&t[r+1]!==void 0){(t[r+1]==="["||t[r+1]==="]")&&(i+=t.slice(o,r)+t[r+1],o=r+2),r++;continue}t[r]==="`"&&(r=Ku(t,r,e.inline.code,n??=new Set))}return o===0?t:i+t.slice(o)}function ru(t,e,i,o,n){let r=e.href,s=e.title||null,a=Z2(t[1],n),l=t[0].charAt(0)==="!",h=o.state.inLink,d=o.state.linkEmitted,p=o.state.inRawBlock;o.state.inLink=!0,o.state.linkEmitted=!1;let b,w=!1,v=!1;try{b=o.inlineTokens(t[1]),w=o.state.linkEmitted,v=!0}finally{o.state.linkEmitted=d,o.state.inLink=h,(l||!v)&&(o.state.inRawBlock=p)}if(!l){if(w){o.state.inRawBlock=p;return}o.state.linkEmitted=!0}return{type:l?"image":"link",raw:i,href:r,title:s,text:a,tokens:b}}function G2(t,e,i,o){let n=i.other.indentCodeCompensation.exec(t);if(n===null)return e;let r=n[1].length;return e.split(`
`).map(s=>{let a=i.other.beginningSpace.exec(s);if(a===null)return s;let[l]=a,h=l.indexOf("	");if(h!==-1&&h<r){if(o)return" ".repeat(4-r)+s.slice(h+1);if(t[r]==="~")return s}return s.slice(Math.min(l.length,r))}).join(`
`)}function Kr(t,e,i){return t.includes("	")?t.replace(i.leadingSpaceTab,o=>rs(o,e)):t}function Zr(t){let e=t.indexOf(`
`);return e<0?t:t.slice(0,e)}function Gr(t,e,i){let o=e.listTextInterrupt.exec(t);return!o||i&&o[0]==="|"}function su(t,e,{other:i}){if(t==="?")return t;if(t)return ju(e,t,i)?"":t;let o=0;for(;o<3&&e[o]===" ";)o++;return e[o]==="<"||e[o]===">"||i.blockquoteListItemStart.test(e)?"?":e[o]!=="`"&&e[o]!=="~"?"":i.blockquoteFenceOpen.exec(e)?.[1]??""}function Q2(t,e,i,o,n){let r=i.split(`
`),s=0,a=0;for(let l of t){if(!e.startsWith(l.raw,s))return;let h=a,d=l.raw.split(`
`);if(s+=l.raw.length,a+=d.length-1,l.type!=="code"||l.codeBlockStyle==="indented")continue;let p=d.at(-1)?d:d.slice(0,-1),b=n.blockquoteFenceOpen.exec(p[0])?.[1],w=n.blockquoteFenceClose.exec(p.at(-1))?.[1];if(!b)continue;let v=n.indentCodeCompensation.exec(l.raw)?.[1].length??0,_=r.slice(h+1,h+p.length-(w?.[0]===b[0]&&w.length>=b.length?1:0));if(!_.some(C=>C.includes("	")))continue;let m=_.map(C=>X2(C,o+v)).join(`
`);l.text=!m||m.endsWith(`
`)?m+`
`:m}}function au(t,e,i){let o=t,n=0,r=t.startsWith(" >")?1:0,s=!0,a;for(;!e.test(o)&&(a=i.other.nestedBlockMarker.exec(o));){let h=t.length-o.length+a[0].search(i.other.nonSpaceChar);s&&(n+=h-r,r=h),s=t[h]!==">",o=o.slice(a[0].length),s||(r=t.length-o.length)}let l=t.search(i.other.nonSpaceChar);return l>1&&t[l]===">"?[o,-1]:[o,s?n+t.length-o.length+o.search(i.other.nonSpaceChar)-r:n]}function lu(t,e){return e.orderedListText.test(t)&&!e.listInterruptsParagraph.test(t)}function J2(t,e,i){let o="",n;for(;n=i.other.nestedListMarkerSpace.exec(t);){let r=rs(n[0],e);if(o+=r,e+=r.length,t=t.slice(n[0].length),r.length-n[1].length>4)break}return o+t}function cu(t,e,i,o,n){if(!e.includes("<"))return!1;let r=o.inline.tag===pl,s=o.inline.autolink===Yu,a=r||s?Wu(n,t)??{src:t,currentSrc:t}:void 0,l=a?a.src.length-t.length:0,h=a?a.lastGt??=a.src.lastIndexOf(">"):0;if(r&&s&&h<=l+i)return!1;let d;for(let p=0;p<e.length;p++){if(e[p]==="\\"){p++;continue}if(e[p]==="`"){p=Ku(e,p,o.inline.code,d??=new Set);continue}if(e[p]!=="<")continue;let b=l+i+p;if(r&&s&&h<=b)return!1;let w=t.slice(i+p),v=(!r||dl(a,b)?o.inline.tag.exec(w):null)||(!s||h>b?o.inline.autolink.exec(w):null);if(v){if(v[0].length>e.length-p)return!0;p+=v[0].length-1}}return!1}function ss(t){if(!t)return!1;let e=t.length-1;for(;e>=0&&t[e].type==="space";){if(t[e].raw.includes(`
`))return!1;e--}let i=t[e];return!i||i.raw.endsWith(`
`)?!1:i.type==="paragraph"||i.type==="text"||i.type==="def"?!0:i.type==="list"?ss(i.items.at(-1)?.tokens):i.type==="blockquote"?ss(i.tokens):!1}function du(t,e){if(t.ahead&&(t.ahead.left-=e)<0)throw new Error}function t0(t,e,i,o){let{state:n,inlineQueue:r,tokens:s}=t,{links:a}=s;i.left-=e.length,i.depth++,t.state={...n,top:!1,lineColumn:o,ahead:i},t.inlineQueue=[],s.links=Object.create(null);try{return ss(t.blockTokens(e,[]))}catch{return!0}finally{t.state=n,t.inlineQueue=r,s.links=a,i.depth--}}function uu(t,e){return t.includes("	")&&t.split(`
`).some(i=>e.tableDelimiterRow.test(i.trimStart().replace(e.nestedContainerMarkers,"")))}function Qr(t,e){return e?.lineColumn?.(t.length-t.indexOf(`
`)-1)===-1}function Jr(t,e){if(!t||!e.other.tableDelimiter.test(t[2]))return;let i=Za(t[1]),o=Za(t[2]);if(i.length===o.length)return[i,o]}function i0(t){let{lexer:e}=t,i=e.options?.extensions;if(e.tokenizer!==t||i?.block?.length||i?.startBlock?.length||e.blockTokens!==as.blockTokens||e.inline!==as.inline)return!1;for(let o in Ga){let n=o;if(t[n]!==Ga[n])return!1}return!0}function Gu(t,e,i){let o=e.exec(t);if(o)return{type:"text",raw:o[0],text:i?o[0]:B2(o[0]),escaped:i}}function C0(t){if(!t)return!1;for(let e in t)if(Object.hasOwn(t,e))return!0;return!1}function S0(t){let{backtickRunOrEscape:e}=it,i=new Set,o="",n=0,r;for(e.lastIndex=0;r=e.exec(t);){let s=r.index,a=r[0].length;if(r[1])o+=t.slice(n,s)+"+".repeat(a),n=s+a;else if(!i.has(a)){let l=Vu(t,s+a,a);l===-1?i.add(a):(o+=t.slice(n,s+a)+t.slice(s+a,l).replaceAll("`","+"),n=l,e.lastIndex=l+a)}}return o+t.slice(n)}function vu(t,e,i){let o=i||$i,n=o.tokenizer;if(e&&t.includes("\r")&&(t=t.replace(it.carriageReturn,`
`)),!n&&!o.extensions&&!o.hooks?.emStrongMask){let h=new me(i);return e?h.inlineTokens(t):h.lex(t)}let r=n?.lexer,s=n?.options,a=n?.rules,l=new me(i);ja.add(l);try{return e?l.inlineTokens(t):l.lex(t)}finally{ja.delete(l),n&&r&&s&&a&&ja.has(r)&&(n.lexer=r,n.options=s,n.rules=a)}}function Qa(t,e=!1){let i;for(let o=0;o<t.length;o++){let n=t[o],r=n;if(n.type==="codespan"||n.type==="escape"||e&&n.type==="text"){let s=pe(n.text,!0);s!==n.text&&(r={...n,text:s})}else if(n.type==="link"&&n.autolink){let s=pe(n.text,!0),a=n.tokens,l=a&&(a.length===1&&a[0].type==="text"&&a[0].text===n.text?s!==n.text?[{...a[0],text:s}]:a:Qa(a,!0));(s!==n.text||l!==a)&&(r=l!==a?{...n,text:s,tokens:l}:{...n,text:s})}else if("tokens"in n&&n.tokens){let s=Qa(n.tokens,e);s!==n.tokens&&(r={...n,tokens:s})}r!==n?(i||(i=t.slice(0,o)),i.push(r)):i&&i.push(n)}return i||t}function yu(t,e,i){let o=(i||$i).renderer,n=o?.parser,r=o?.options,s=new Ze(i);if(!o)return e?s.parseInline(t):s.parse(t);Ya.add(s);try{return e?s.parseInline(t):s.parse(t)}finally{Ya.delete(s),n&&r&&Ya.has(n)&&(o.parser=n,o.options=r)}}function Yi(t,e){if(Array.isArray(e))for(let i=0;i<e.length;i++)t.push(e[i]);else t.push(e)}function gt(t,e){return So.parse(t,e)}function T0(t,e){return So.parseInline(t,e)}function z0(...t){return So.use(...t),gt.defaults=So.defaults,xu(gt.defaults),gt}var $i,Zo,ku,Xa,Cu,Su,Wa,Lu,Ef,_f,Tf,cs,zf,Xi,Au,tl,el,Eu,Go,$f,If,Rf,Of,Mf,it,_u,Pf,il,Df,Ff,ol,Tu,Bf,hs,zu,$u,nl,qf,Zd,Iu,Uf,rl,Hf,Wf,Vf,Ru,jf,Yf,Xf,Kf,Ou,Zf,Ii,Qo,Jo,Gf,Qf,Mu,Jf,t2,e2,Pu,i2,o2,n2,r2,Du,s2,a2,l2,c2,h2,d2,u2,p2,m2,f2,g2,b2,w2,v2,y2,Fu,os,ds,x2,k2,C2,S2,L2,A2,E2,Gd,_2,T2,sl,z2,$2,al,I2,R2,ll,O2,M2,qn,qu,Ka,P2,Co,Ce,F2,Qd,q2,zi,cl,pl,Yu,Xu,nu,hu,e0,ne,Ie,Ga,as,pu,mu,Bn,fu,o0,Nn,n0,gu,r0,s0,ts,a0,l0,c0,es,bu,Va,wu,h0,d0,u0,p0,m0,is,f0,g0,b0,w0,v0,y0,x0,k0,St,ja,me,ls,ml,Ya,Ze,ko,L0,A0,E0,_0,So,aC,lC,cC,hC,dC,uC,Qu=y(()=>{$i=Ja();Zo={exec:()=>null};ku=/(^|[^\[])\^/g;Xa=((t="")=>{try{return!!new RegExp("(?<=1)(?<!1)"+t)}catch{return!1}})(),Cu=/(?!-[ \t])(?:\|[ \t]*)?:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*(?:\|[ \t]*)?/,Su=O(/^ *([^\n ][^\n]*)\n {0,3}(delimiter)/).replace("delimiter",Cu).getRegex(),Wa=/\[[\t\fxX\p{Z}]\]/u,Lu={codeRemoveIndent:/^(?: {0,3}\t| {1,4})/gm,codeTrailingBlankLine:/\n[ \t]+$/,listInterruptsParagraph:/^ {0,3}(?:[*+-]|0{0,8}1[.)])[ \t]+[^ \t\n]/,indentCodeCompensation:/^( {1,3})(?:`{3}|~{3})/,beginningSpace:/^[ \t]{1,3}/,endingHash:/#$/,startingSpaceChar:/^ /,endingSpaceChar:/ $/,endingSpaceTabChar:/[ \t]$/,nonSpaceChar:/[^ ]/,newLineCharGlobal:/\n/g,tabCharGlobal:/\t/g,leadingSpaceTab:/^[ \t]+/,leadingSpaceTabGlobal:/^[ \t]+/gm,multipleSpaceGlobal:/\s+/g,multipleSpaceTabGlobal:/[ \t\r\n]+/g,blankLine:/^[ \t]*$/,doubleBlankLine:/\n[ \t]*\n[ \t]*$/,textIndentedContinuation:/^(?:\n(?: {4}| {0,3}\t)[ \t]*[^ \t\n][^\n]*)+/,blockquoteStart:/^ {0,3}>/,blockquoteSetextReplace:/\n {0,3}((?:=+|-+)[ \t]*)(?=\n|$)/g,blockquoteSetextReplace2:/^ {0,3}>[ \t]?/gm,blockquoteMarkerWhitespace:/^( {0,3}>)(\t[ \t]*)/gm,blockquoteFenceOpen:/^ {0,3}(`{3,}(?=[^`]*$)|~{3,})/,blockquoteFenceClose:/^ {0,3}(`{3,}|~{3,})[ \t]*$/,blockquoteListItemStart:/^ {0,3}(?:[*+-]|\d{1,9}[.)])(?:[ \t]|$)/,nestedBlockMarker:/^ {0,3}(?:(?:[*+-]|\d{1,9}[.)])(?: |$)|> ?)/,onlyMarkers:/^[-*+>\d.) \t]*[-*+>.)][ \t]*$/,listSetextUnderline:/^ {0,3}(?:=+|-+)[ \t]*$/,setextContinuationIndent:/\n[ \t]+/g,listReplaceNesting:/^ {1,4}(?=( {4})*[^ ])/g,listIsTask:O(/^marker[ \t]+\S/,"u").replace("marker",Wa).getRegex(),listReplaceTask:O(/^marker[ \t]+/,"u").replace("marker",Wa).getRegex(),listTaskCheckbox:Wa,anyLine:/\n.*\n/,hrefBrackets:/^<([^\n]*)>$/,tableHeader:O(/^header(?:\n|$)/).replace("header",Su).getRegex(),tableDelimiter:/[:|]/,tableDelimiterRow:O(/^(?=[- \t]*[:|])[ \t]*delimiter$/).replace("delimiter",Cu).getRegex(),tableContent:/[^ \t\r\n]/,tableRowBlankLine:/\n[ \t]*$/,tableAlignChars:/^\||\|[ \t]*$/g,tableAlignRight:/^[ \t]*-+:[ \t]*$/,tableAlignCenter:/^[ \t]*:-+:[ \t]*$/,tableAlignLeft:/^[ \t]*:-+[ \t]*$/,startATag:/^<a /i,endATag:/^<\/a>/i,startPreScriptTag:/^<(pre|code|kbd|script)(\s|>)/i,endPreScriptTag:/^<\/(pre|code|kbd|script)(\s|>)/i,startAngleBracket:/^</,endAngleBracket:/>$/,pedanticHrefTitle:/^([^'"]*[^\s])\s+(['"])(.*)\2/,unicodeAlphaNumeric:/[\p{L}\p{N}\p{M}\p{Cf}]/u,backtickRunOrEscape:/`+|\\([\p{P}\p{S}])/gu,numericCharacterReference:/&#(?:(\d{1,7})|[Xx]([A-Fa-f0-9]{1,6}));/,numericCharacterReferenceOrAmpersand:/&#(?:(\d{1,7})|[Xx]([A-Fa-f0-9]{1,6}));|&(?!(#\d{1,7}|#[Xx][a-fA-F0-9]{1,6}|\w+);)/g,escapeTest:/[&<>"']/,escapeReplace:/[&<>"']/g,escapeTestNoEncode:/[<>"']|&(?!(#\d{1,7}|#[Xx][a-fA-F0-9]{1,6}|\w+);)/,escapeReplaceNoEncode:/[<>"']|&(?!(#\d{1,7}|#[Xx][a-fA-F0-9]{1,6}|\w+);)/g,caret:ku,percentDecode:/%25/g,unchangedUrl:/^[\w\-.!~*'();/?:@&=+$,#%]*$/,findPipe:/\|/g,splitPipe:/ \|/,slashPipe:/\\\|/g,carriageReturn:/\r\n|\r/g,spaceLine:/^ +$/gm,notSpaceStart:/^\S*/,endingNewline:/\n$/,listItemRegex:t=>new RegExp(`^( {0,3}${t})((?:[	 ][^\\n]*)?(?:\\n|$))`),nextBulletRegex:xo(t=>new RegExp(`^ {0,${t}}(?:[*+-]|\\d{1,9}[.)])((?:[ 	][^\\n]*)?(?:\\n|$))`)),hrRegex:xo(t=>new RegExp(`^ {0,${t}}((?:-[ 	]*){3,}|(?:_[ 	]*){3,}|(?:\\*[ 	]*){3,})(?:\\n+|$)`)),fencesBeginRegex:xo(t=>new RegExp(`^ {0,${t}}(?:\`{3,}(?=[^\`\\n]*(?:\\n|$))|~~~)`)),headingBeginRegex:xo(t=>new RegExp(`^ {0,${t}}#{1,6}(?:[ \\t\\n]|$)`)),pedanticHeadingBeginRegex:xo(t=>new RegExp(`^ {0,${t}}#`)),htmlBeginRegex:xo(t=>new RegExp(`^ {0,${t}}(?:</?(?:${tl})(?:[ \\t]+|\\n|$|/?>)|<(?:(?:script|pre|style|textarea)(?:[\\s>]|$)|!--)|<\\?|<![A-Za-z]|<!\\[CDATA\\[)`,"i")),blockquoteBeginRegex:xo(t=>new RegExp(`^ {0,${t}}>`)),nestedContainerMarkers:/^(?: {0,3}(?:(?:[*+-]|\d{1,9}[.)])[ \t]+|>[ \t]?))+/,nestedListMarkerSpace:/^([*+-]|\d{1,9}[.)])[ \t]+/,listTextInterrupt:/^(?:[><]|#{1,6}(?:[ \t]|$)|```|~~~|(?:[*+-]|\d{1,9}[.)])(?:[ \t]|$)|(?:=+|-+)[ \t]*$|(?:[-*_][ \t]*){3,}$)|\|/,orderedListText:/^ {0,3}\d{1,9}[.)][ \t]+[^ \t\n]/},Ef=/^(?:[ \t]*(?:\n|$))+/,_f=/^((?: {4}| {0,3}\t)[^\n]+(?:\n(?:[ \t]*(?:\n|$))*)?)+/,Tf=/^ {0,3}(`{3,}(?=[^`\n]*(?:\n|$))|~{3,})([^\n]*)(?:\n|$)(?:|([\s\S]*?)(?:\n|$))(?: {0,3}(?:(?=`)\1`*|(?=~)\1~*)[ \t]*(?=\n|$)|$)/,cs=/^ {0,3}((?:-[\t ]*){3,}|(?:_[ \t]*){3,}|(?:\*[ \t]*){3,})(?:\n+|$)/,zf=/^ {0,3}(#{1,6})(?=[ \t\n]|$)([^\n]*)(?:\n+|$)/,Xi=/ {0,3}#{1,6}(?:[ \t\n]|$)/,Au=/ {0,3}(?:[*+-]|\d{1,9}[.)])/,tl="address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|meta|nav|noframes|ol|optgroup|option|p|param|search|section|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul",el=O(" {0,3}(?:</?(?:tag)(?:[ \\t]+|\\n|/?>)|<(?:(?:script|pre|style|textarea)(?:[\\s>]|$)|!--)|<\\?|<![A-Za-z]|<!\\[CDATA\\[)").replace("tag",tl).getRegex(),Eu=/^(?!bull |blockCode|fences|blockquote|heading|html)((?:lineChar|\n(?![ \t]*\n|listInterrupt|fences|blockquote|heading|hr|html))+?)\n {0,3}(=+|-+)[ \t]*(?:\n+|$)/,Go=(t,e,i=Lu.listInterruptsParagraph)=>O(t).replace(/listInterrupt/g,i).replace(/bull/g,Au).replace(/blockCode/g,/(?: {4}| {0,3}\t)/).replace(/fences/g,/ {0,3}(?:`{3,}(?=[^`\n]*(?:\n|$))|~{3,})/).replace(/blockquote/g,/ {0,3}>/).replace(/heading/g,e).replace(/hr/g,/ {0,3}(?:(?:-[\t ]*){3,}|(?:_[ \t]*){3,}|(?:\*[ \t]*){3,})(?:\n+|$)/).replace(/html/g,el).getRegex(),$f=Go(O(Eu).replace("lineChar",/[^\n]/).getRegex(),Xi),If=/^(?!listInterrupt|fences|blockquote|heading|html)((?:[^\n]|\n(?![ \t]*\n|listInterrupt|fences|blockquote|heading|hr|html))+?)\n {0,3}(=+|-+)[ \t]*(?:\n+|$)/,Rf=/^(?:bull |blockCode)/,Of=/^(?:[ \t]*(?:\n|$)|listInterrupt|fences|blockquote|heading|hr|html)/,Mf=/\n(?:[ \t]*\n|listInterrupt|fences|blockquote|heading|hr|html)/,it={...Lu,lheadingStartBlocker:Go(Rf,Xi),lheadingLineInterrupt:Go(Of,Xi),lheadingContInterrupt:Go(Mf,Xi)},_u=/^([^\n]+(?:\n(?!hr|heading|lheading|blockquote|fences|list|html|table|[ \t]+\n)[^\n]+)*)/,Pf=/^[^\n]+/,il=/(?!\s*\])(?:\\[\s\S]|[^\[\]\\\n]|\n(?![ \t]*\n))+/,Df=O(/^ {0,3}\[(label)\]:[ \t]*(?:\n[ \t]*)?([^<\x00-\x20\x7f][^\x00-\x20\x7f]*|<(?:\\.|[^\n<>\\])*>)(?:(?:[ \t]+(?:\n[ \t]*)?|[ \t]*\n[ \t]*)(title))?[ \t]*(?:\n+|$)/).replace("label",il).replace("title",/(?:"(?:\\[^\n]|\\(?=\n)|[^"\\\n]|\n(?![ \t]*\n))*"|'(?:\\[^\n]|\\(?=\n)|[^'\\\n]|\n(?![ \t]*\n))*'|\((?:\\[^\n]|\\(?=\n)|[^()\\\n]|\n(?![ \t]*\n))*\))/).getRegex(),Ff=O(/^(bull)([ \t][^\n]*?)?(?:\n|$)/).replace(/bull/g,Au).getRegex(),ol=/<!--(?:-?>|[\s\S]*?(?:-->|$))/,Tu=/[ \t]+[a-zA-Z:_][\w.:-]*(?:[ \t]*=[ \t]*"[^"\n]*"|[ \t]*=[ \t]*'[^'\n]*'|[ \t]*=[ \t]*[^\s"'=<>`]+)?/,Bf=O("^ {0,3}(?:<(script|pre|style|textarea)(?:[\\s>]|$)[\\s\\S]*?(?:</(?:script|pre|style|textarea)>[^\\n]*\\n*|$)|comment[^\\n]*(\\n+|$)|<(?=\\?)[\\s\\S]*?(?:\\?>[^\\n]*\\n*|$)|<![A-Z][\\s\\S]*?(?:>[^\\n]*\\n*|$)|<!\\[CDATA\\[[\\s\\S]*?(?:\\]\\]>[^\\n]*\\n*|$)|</?(tag)(?:[ \\t]+|\\n|/?>|$)[\\s\\S]*?(?:(?:\\n[ 	]*)+\\n|$)|<(?!(?:script|pre|style|textarea)(?![a-z0-9-]))([a-z][a-z0-9-]*)(?:attribute)*?[ \\t]*/?>(?=[ \\t]*(?:\\n|$))[\\s\\S]*?(?:(?:\\n[ 	]*)+\\n|$)|</[a-z][a-z0-9-]*[ \\t]*>(?=[ \\t]*(?:\\n|$))[\\s\\S]*?(?:(?:\\n[ 	]*)+\\n|$))","i").replace("comment",ol).replace("tag",tl).replace("attribute",Tu).getRegex(),hs=(t,e=Xi,i=!1)=>O(_u).replace("hr",cs).replace("heading",e).replace("|lheading","").replace(i?"table":"|table",i?it.tableHeader:"").replace("blockquote"," {0,3}>").replace("fences"," {0,3}(?:`{3,}(?=[^`\\n]*(?:\\n|$))|~~~)[^\\n]*(?:\\n|$)").replace("list",t).replace("html",el).getRegex(),zu=hs(it.listInterruptsParagraph),$u=hs(it.listInterruptsParagraph,Xi,!0);nl=/ {0,3}(?:[*+-]|\d{1,9}[.)])(?:[ \t]|\n|$)/,qf=hs(nl),Zd=/ {0,3}> ?(?:(?!blank)(paragraph)|[^\n]*)(?:\n|$)/,Iu=t=>O(/^(first)(?:next)*/).replace("first",O(Zd).replace("blank",/[ \t]*(?:\n|$)| {4}/).getRegex()).replace("next",O(Zd).replace("blank",/[ \t]*(?:\n|$)/).getRegex()).replace(/paragraph/g,t).getRegex(),Uf=Iu(qf),rl={blockquote:Uf,code:_f,def:Df,fences:Tf,heading:zf,hr:cs,html:Bf,lheading:$f,lheadingAfterDef:Go(If,Xi),list:Ff,newline:Ef,paragraph:zu,table:Zo,text:Pf},Hf=O(/ {0,3}<(?:(?!(?:script|pre|style|textarea)(?![a-z0-9-]))[a-z][a-z0-9-]*(?:attribute)*?[ \t]*\/?|\/[a-z][a-z0-9-]*[ \t]*)>[ \t]*(?:\n|$)/,"i").replace("attribute",Tu).getRegex(),Wf=O(/^header(?:\n((?:(?![ \t]*\n|hr|heading|blockquote|code|fences|list|html|tagLine)[^\n]*(?:\n|$))*)\n*|$)/,"i").replace("header",Su).replace("hr",cs).replace("heading",Xi).replace("blockquote"," {0,3}>").replace("code","(?: {4}| {0,3}	)[^\\n]").replace("fences"," {0,3}(?:`{3,}(?=[^`\\n]*(?:\\n|$))|~~~)[^\\n]*(?:\\n|$)").replace("list",nl).replace("html",el).replace("tagLine",Hf).getRegex(),Vf={...rl,table:Wf,paragraph:$u},Ru=/ {0,3}#{1,6}(?:\s|$)/,jf=Go(O(Eu).replace("lineChar",/./).getRegex(),Ru,/bull /),Yf={...rl,blockquote:Iu(hs(nl,Ru)),html:O(`^ *(?:comment(?: *\\n|\\s*$)|<(tag)[\\s\\S]+?</\\1>(?: *\\n{2,}|\\s*$)|<tag(?:"[^"]*"|'[^']*'|\\s[^'"/>\\s]*)*?/?>(?: *\\n{2,}|\\s*$))`).replace("comment",ol).replace(/tag/g,"(?!(?:a|em|strong|small|s|cite|q|dfn|abbr|data|time|code|var|samp|kbd|sub|sup|i|b|u|mark|ruby|rt|rp|bdi|bdo|span|br|wbr|ins|del|img)\\b)\\w+(?!:|[^\\w\\s@]*@)\\b").getRegex(),def:/^ *\[([^\]]+)\]: *<?([^\s>]+)>?(?: +(["(][^\n]+[")]))? *(?:\n+|$)/,heading:/^(#{1,6})(.*)(?:\n+|$)/,fences:Zo,lheading:/^(.+?)\n {0,3}(=+|-+) *(?:\n+|$)/,paragraph:O(_u).replace("hr",cs).replace("heading",` *#{1,6} *[^
]`).replace("|table","").replace("blockquote"," {0,3}>").replace("|fences","").replace("|list","").replace("|html","").replace("lheading",jf).getRegex()},Xf=/^\\([!"#$%&'()*+,\-./:;<=>?@\[\]\\^_`{|}~])/,Kf=/^(`+)([^`]|[^`][\s\S]*?[^`])\1(?!`)/,Ou=/^( {2,}|\\)\n(?![ \t\n]*$)[ \t]*/,Zf=/^(`+|[^`])(?:(?= {2,}\n)|[\s\S]*?(?:(?=[\\<!\[`*_]|\b_|$)|[^ ](?= {2,}\n)))/,Ii=/[\p{P}\p{S}]/u,Qo=/[\s\p{P}\p{S}]/u,Jo=/[^\s\p{P}\p{S}]/u,Gf=O(/^((?![*_])punctSpace)/,"u").replace(/punctSpace/g,Qo).getRegex(),Qf=/[\p{Pi}\p{Ps}"']/u,Mu=/(?!~)[\p{P}\p{S}]/u,Jf=/(?!~)[\s\p{P}\p{S}]/u,t2=/(?:[^\s\p{P}\p{S}]|~)/u,e2=O(/link|precode-code|html/,"g").replace("link",/\[(?:[^\[\]`]|(?<a>`+)[^`]+\k<a>(?!`))*?\]\((?:\\[\s\S]|[^\\\(\)]|\((?:\\[\s\S]|[^\\\(\)])*\))*\)/).replace("precode-",Xa?"(?<!`)()":"(^^|[^`])").replace("code",/(?<b>`+)[^`]+\k<b>(?!`)/).replace("html",/<(?! )(?:[^<>]*?>|(?=[^<>]*<))/).getRegex(),Pu=/^(?:\*+(?:((?!\*)punct)|([^\s*]))?)|^_+(?:((?!_)punct)|([^\s_]))?/,i2=O(Pu,"u").replace(/punct/g,Ii).getRegex(),o2=O(Pu,"u").replace(/punct/g,Mu).getRegex(),n2=/^(?:\*+(?:((?!\*)(?!openQuote)punct)|([^\s*]))?)|^_+(?:((?!_)(?!openQuote)punct)|([^\s_]))?/,r2=O(n2,"u").replace(/openQuote/g,Qf).replace(/punct/g,Ii).getRegex(),Du="^[^_*]*?__[^_*]*?\\*[^_*]*?(?=__)|[^*]+(?=[^*])|(?!\\*)punct(\\*+)(?=[\\s]|$)|notPunctSpace(\\*+)(?!\\*)(?=punctSpace|$)|(?!\\*)punctSpace(\\*+)(?=notPunctSpace)|[\\s](\\*+)(?!\\*)(?=punct)|(?!\\*)punct(\\*+)(?!\\*)(?=punct)|notPunctSpace(\\*+)(?=notPunctSpace)",s2=O(Du,"gu").replace(/notPunctSpace/g,Jo).replace(/punctSpace/g,Qo).replace(/punct/g,Ii).getRegex(),a2=O(Du,"gu").replace(/\(\?=\[\\s\]\|\$\)/g,"(?=~*(?:[\\s]|$))").replace(/\(\?=punctSpace\|\$\)/g,"(?=~*(?:punctSpace|$))").replace(/\(\?=notPunctSpace\)/g,`(?=~*${Jo.source})`).replace(/\(\?=punct\)/g,"(?=~*punct)").replace(/notPunctSpace/g,t2).replace(/punctSpace/g,Jf).replace(/punct/g,Mu).getRegex(),l2="^[^_*]*?__[^_*]*?\\*[^_*]*?(?=__)|[^*]+(?=[^*])|(?!\\*)punct(\\*+)(?=[\\s]|$)|notPunctSpace(\\*+)(?!\\*)(?=punctSpace|$)|(?!\\*)[\\s](\\*+)(?=notPunctSpace)|[\\s](\\*+)(?!\\*)(?=punct)|(?!\\*)punct(\\*+)(?!\\*)(?=punct)|(?:(?!\\*)punct|notPunctSpace)(\\*+)(?!\\*)(?=notPunctSpace)",c2=O(l2,"gu").replace(/notPunctSpace/g,Jo).replace(/punctSpace/g,Qo).replace(/punct/g,Ii).getRegex(),h2=O("^[^_*]*?\\*\\*[^_*]*?_[^_*]*?(?=\\*\\*)|[^_]+(?=[^_])|(?!_)punct(_+)(?=[\\s]|$)|notPunctSpace(_+)(?!_)(?=punctSpace|$)|(?!_)punctSpace(_+)(?=notPunctSpace)|[\\s](_+)(?!_)(?=punct)|(?!_)punct(_+)(?!_)(?=punct)","gu").replace(/notPunctSpace/g,Jo).replace(/punctSpace/g,Qo).replace(/punct/g,Ii).getRegex(),d2="^[^_*]*?\\*\\*[^_*]*?_[^_*]*?(?=\\*\\*)|[^_]+(?=[^_])|(?!_)punct(_+)(?=[\\s]|$)|notPunctSpace(_+)(?!_)(?=punctSpace|$)|(?!_)[\\s](_+)(?=notPunctSpace)|[\\s](_+)(?!_)(?=punct)|(?!_)punct(_+)(?!_)(?=punct)|(?:(?!_)punct|notPunctSpace)(_+)(?!_)(?=notPunctSpace)",u2=O(d2,"gu").replace(/notPunctSpace/g,Jo).replace(/punctSpace/g,Qo).replace(/punct/g,Ii).getRegex(),p2=O(/^~~?(?:((?!~)punct)|[^\s~])/,"u").replace(/punct/g,Ii).getRegex(),m2="^[^~]+(?=[^~])|(?!~)punct(~~?)(?=[\\s]|$)|notPunctSpace(~~?)(?!~)(?=punctSpace|$)|(?!~)punctSpace(~~?)(?=notPunctSpace)|[\\s](~~?)(?!~)(?=punct)|(?!~)punct(~~?)(?!~)(?=punct)|notPunctSpace(~~?)(?=notPunctSpace)",f2=O(m2,"gu").replace(/notPunctSpace/g,Jo).replace(/punctSpace/g,Qo).replace(/punct/g,Ii).getRegex(),g2=/\\([!"#$%&'()*+,\-./:;<=>?@\[\]\\^_`{|}~])/g,b2=O(/(`+)(?:[^`]|[^`][\s\S]*?[^`])\1(?!`)|`+|\\(punct)/,"gu").replace(/punct/g,Ii).getRegex(),w2=O(/^<(scheme:[^ \x00-\x1f<>]*|email)>/).replace("scheme",/[a-zA-Z][a-zA-Z0-9+.-]{1,31}/).replace("email",/[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+(@)[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+(?![-_])/).getRegex(),v2=O(ol).replace("(?:-->|$)","-->").getRegex(),y2=O("^comment|^</[a-zA-Z][a-zA-Z0-9-]*\\s*>|^<[a-zA-Z][a-zA-Z0-9-]*(?:attribute)*?\\s*/?>|^<\\?[\\s\\S]*?\\?>|^<![a-zA-Z][\\s\\S]*?>|^<!\\[CDATA\\[[\\s\\S]*?\\]\\]>").replace("comment",v2).replace("attribute",/\s+[a-zA-Z:_][\w.:-]*(?:\s*=\s*"[^"]*"|\s*=\s*'[^']*'|\s*=\s*[^\s"'=<>`]+)?/).getRegex(),Fu=/\[(?:\\[\s\S]|[^\[\]\\])*\]/,os=O(/(?:\[(?:brackets|\\[\s\S]|[^\[\]\\])*\]|\\[\s\S]|`+(?!`)[^`]*?`+(?!`)|``+(?=\])|[^\[\]\\`])*?/).replace("brackets",Fu).getRegex(),ds=/\\[^ \t\n\x00-\x1f]|\\(?=[ \t\n])|[^ \t\n\x00-\x1f\\()]/,x2=O(/\((?:char)*\)/).replace("char",ds).getRegex(),k2=O(/\((?:char|p1)*\)/).replace("char",ds).replace("p1",x2).getRegex(),C2=O(/\((?:char|p2)*\)/).replace("char",ds).replace("p2",k2).getRegex(),S2=O(/(?!<)(?:char|p3)+/).replace("char",ds).replace("p3",C2).getRegex(),L2=O(/^!?\[(label)\]\([ \t\n]*(href)(?:(?:[ \t]+(?:\n[ \t]*)?|\n[ \t]*)(title))?[ \t\n]*\)/).replace("label",os).replace("href",O(/<(?:\\.|[^\n<>\\])*>|bareHref|(?=\))/).replace("bareHref",S2).getRegex()).replace("title",/"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*'|\((?:\\[\s\S]|[^()\\])*\)/).getRegex(),A2=O(/^!?\[(label)\]\[(ref)\]/).replace("label",os).replace("ref",il).getRegex(),E2=O(/^!?\[(ref)\](?:\[\])?/).replace("ref",il).getRegex(),Gd=/(?!\s*\])(?:\\[\s\S]|[^\[\]\\]){1,999}/,_2=O(/(?:[^\[\]\\`]*(?:\[(?:brackets|\\[\s\S]|[^\[\]\\])*\]|\\[\s\S]|`+(?!`)[^`]*?`+(?!`)|``+(?=\]))){0,999}?[^\[\]\\`]*?/).replace("brackets",Fu).getRegex(),T2=O("reflink|nolink(?!\\()","g").replace("reflink",O(/^!?\[(label)\]\[(ref)\]/).replace("label",_2).replace("ref",Gd).getRegex()).replace("nolink",O(/^!?\[(ref)\](?:\[\])?/).replace("ref",Gd).getRegex()).getRegex(),sl=/[hH][tT][tT][pP][sS]?|[fF][tT][pP]/,z2=/(?:[\w-]|\\[-_])/,$2=/\\?\.(?=[a-zA-Z0-9])/,al=O(/(?:char+dot)+char*[a-zA-Z0-9](?!char|dot)/).replace(/char/g,z2).replace(/dot/g,$2).getRegex(),I2=O(/(?:[A-Za-z0-9._+-]|\\[._+-])+(@)domain/).replace("domain",al).getRegex(),R2=O(/(?:mailto:email|xmpp:email(?:\/[A-Za-z0-9@.]+)?)/).replace(/email/g,/(?:[A-Za-z0-9._+-]|\\[._+-])+@domain/).replace(/domain/g,al).getRegex(),ll={anyPunctuation:g2,anyPunctuationOutsideCode:b2,autolink:w2,blockSkip:e2,br:Ou,code:Kf,del:Zo,delLDelim:Zo,delRDelim:Zo,emStrongLDelim:i2,emStrongRDelimAst:s2,emStrongRDelimUnd:h2,escape:Xf,link:L2,nolink:E2,punctuation:Gf,reflink:A2,reflinkSearch:T2,tag:y2,text:Zf,url:Zo},O2={...ll,emStrongLDelim:r2,emStrongRDelimAst:c2,emStrongRDelimUnd:u2,link:O(/^!?\[(label)\]\((.*?)\)/).replace("label",os).getRegex(),reflink:O(/^!?\[(label)\]\s*\[([^\]]*)\]/).replace("label",os).getRegex()},M2=/(?:[\w-]+\.){0,10}?[a-zA-Z0-9-]*_(?:[\w-]*\.[\w-]+|[\w-]+|(?=[^\s<]))(?!\.?[\w-])/;qn={...ll,emStrongRDelimAst:a2,emStrongLDelim:o2,delLDelim:p2,delRDelim:f2,url:O(/^emailProtocol|^((?:protocol):\/\/|www\.)(?!invalidDomain)(?:[a-zA-Z0-9\-]+\.?)+[^\s<]*|^email/).replace("invalidDomain",M2).replace("emailProtocol",R2).replace("protocol",sl).replace("email",I2).getRegex(),del:/^(~~?)(?=[^\s~])((?:\\[\s\S]|[^\\])*?(?:\\[\s\S]|[^\s~\\]))\1(?=[^~]|$)/,text:Bu(!0)},qu={...qn,br:O(Ou).replace("{2,}","*").getRegex(),text:Nu(qn.text)},Ka={bare:O(/(^|[^A-Za-z0-9._+\\-]|\\(?![._+-]))(?:[A-Za-z0-9._+-]|\\[._+-])+(?=@domain)/,"g").replace("domain",al).getRegex(),urlStart:O(/^(?:(?:protocol):\/\/|www\.[a-zA-Z0-9-]|(?:mailto|xmpp):)/).replace("protocol",sl).getRegex(),text:Bu(!1)},P2={...Ka,text:Nu(Ka.text)};Co={normal:rl,gfm:Vf,pedantic:Yf},Ce={normal:ll,gfm:qn,breaks:qu,pedantic:O2},F2={"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"},Qd=t=>F2[t];q2=`?!.,:*_'"~`;zi=new WeakMap,cl=0;pl=Ce.normal.tag,Yu=Ce.normal.autolink,Xu=Ce.normal.code,nu=Ce.normal.anyPunctuationOutsideCode;hu=new WeakMap;e0=new Set(["code","heading","hr","html","table"]),ne=class Zu{options;rules;lexer;constructor(e){this.options=e||$i}space(e){let i=this.rules.block.newline.exec(e);if(i&&i[0].length>0)return{type:"space",raw:i[0]}}code(e){let i=this.lexer?.state.lastToken?.type;if(!this.options.pedantic&&(i==="def"||this.options.gfm&&(i==="paragraph"||i==="text")))return;let o=this.rules.block.code.exec(e);if(o){let n=this.options.pedantic?o[0]:tu(o[0]).replace(this.rules.other.codeTrailingBlankLine,""),r=n.replace(this.rules.other.codeRemoveIndent,"");return{type:"code",raw:n,codeBlockStyle:"indented",text:r}}}fences(e){let i=this.rules.block.fences.exec(e);if(i){let o=i[0],n=G2(o,i[3]||"",this.rules,this.lexer.state.top&&!this.lexer.state.inBlockquote);i[3]!==void 0&&(n===""||n.endsWith(`
`))&&(n+=`
`);let r=i[2];if(r){let s=0,a=r.length;for(;s<a&&(r[s]===" "||r[s]==="	");)s++;for(;a>s&&(r[a-1]===" "||r[a-1]==="	");)a--;r=r.slice(s,a).replace(this.rules.inline.anyPunctuation,"$1")}return{type:"code",raw:o,lang:r,text:n}}}heading(e){let i=this.rules.block.heading.exec(e);if(i){let o;if(this.options.pedantic)o=i[2].trim(),this.rules.other.endingHash.test(o)&&(o=di(o,"#").trim());else{if(o=Ko(i[2]),this.rules.other.endingHash.test(o)){let n=di(o,"#");(!n||this.rules.other.endingSpaceTabChar.test(n))&&(o=Ko(n))}o=o.replace(this.rules.other.leadingSpaceTab,"")}return{type:"heading",raw:di(i[0],`
`),depth:i[1].length,text:o,tokens:this.lexer.inline(o)}}}hr(e){let i=this.rules.block.hr.exec(e);if(i)return{type:"hr",raw:di(i[0],`
`)}}blockquote(e){let i=this.rules.block.blockquote.exec(e);if(i){let o=di(i[0],`
`).split(`
`),n=o.length,r=[],s=[],{pedantic:a,gfm:l}=this.options,h=l&&!a,{state:d}=this.lexer,{other:p}=this.rules,{top:b,lineColumn:w,inBlockquote:v,lastToken:_}=d,m=i[0].includes("	"),C=w&&m?new Map:void 0,T=0,E=0,$=0,S,k="";du(d,i[0].length),d.inBlockquote=!0,d.lineColumn=C&&(z=>C.get(T-1-z)??0);try{for(;E<n;){let z=S?n:E;for(;z<n&&!p.blockquoteStart.test(o[z])&&!(z>E&&h&&p.tableDelimiterRow.test(o[z]));)z++;for(;z<n&&p.blockquoteStart.test(o[z]);)z++;let M=o.slice(E,z);m&&!S&&b&&!v&&K2(M);let I=$;for(let W=0;W<M.length;W++){let F=M[W];if(F[0]===">"||p.blockquoteStart.test(F)){let ot=F.indexOf(">")+1;F=F.slice(ot);let mt=F[0]===" "||F[0]==="	";if(m){let H=(w?.(e.length-I)??0)+ot;F[0]==="	"&&S?.type!=="blockquote"&&(F=Kr(F,H,p)),C?.set(T,H+Number(mt))}mt&&(F=F.slice(1))}else!S&&W&&p.listSetextUnderline.test(F)?F="    "+F.trimStart():S?.type==="list"&&h&&p.tableDelimiterRow.test(F)&&(F=F.trimStart());I+=o[E+W].length+1,T+=F.length+1,M[W]=F}let R=M.join(`
`);if(S){let W=S.raw+k,F=W+`
`+R;d.lastToken=s.at(-1),d.top=b;let ot=this[S.type](F);s.push(ot);let mt=ot.raw.slice(W.length).split(`
`).length-1;if(S.type==="blockquote"){F.slice(ot.raw.length)===`
`&&(mt=M.length);let H=r.pop();r.push(H.slice(0,Math.max(0,H.length-k.length-S.text.length))+ot.text)}for(let H=0;H<mt;H++){let J=o[E++];$+=J.length+1,S.type==="list"&&r.push(p.blockquoteStart.test(J)?M[H]:J)}if(S=void 0,E===n||!p.blockquoteStart.test(o[E]))break;continue}if(E=z,$=I,r.push(R),d.top=!0,d.lastToken=_,this.lexer.blockTokens(R,s,!0),z===n)break;let N=s.length-1;if(k="",!a)for(;s[N]?.type==="space";)k=s[N--].raw+k;let G=s[N]?.type;if(e0.has(G)||G==="list"&&!a&&!ss(s[N].items.at(-1)?.tokens))break;(G==="blockquote"||G==="list")&&(S=s[N],s.length=N)}}finally{d.lineColumn=w,d.top=b,d.inBlockquote=v,d.lastToken=_}return{type:"blockquote",raw:e.slice(0,$-1),tokens:s,text:r.join(`
`)}}}list(e){let{block:i,other:o}=this.rules,n=i.list.exec(e);if(n){let{state:r,inlineQueue:s}=this.lexer,{pedantic:a,gfm:l}=this.options,h=l&&!a,d=r.lastToken?.type;if(!a&&(d==="text"||d==="def")&&!o.listInterruptsParagraph.test(e))return;let p=e,b=n[1].trim(),w=b.length>1,v={type:"list",raw:"",ordered:w,start:w?+b.slice(0,-1):"",loose:!1,items:[]},_=o.listItemRegex(w?"\\d{1,9}\\"+b.slice(-1):a?"[*+-]":"\\"+b),{lineColumn:m,top:C,ahead:T}=r,E=[],$=!1,S=!this.options.pedantic&&this.fences===Zu.prototype.fences&&!this.options.extensions?.block?.length,k=[];for(;e&&(n=_.exec(e))&&!i.hr.test(e);){let I="",R,N=0,G=!1,W=m?.(e.length)??0,F=e;e=e.slice(n[0].length);let ot=Zr(n[2]),mt=n[1].length,H=a?rs(ot,mt):Kr(ot,W+mt,o),J=o.blankLine.test(H),B=J?Zr(e):"",Ge=J?1:H.search(o.nonSpaceChar);Ge>4&&(Ge=1);let zt=a?2:mt+Ge;if(a?I=H.replace(o.leadingSpaceTab,""):J||(H=H.slice(Ge),r.top&&!r.inBlockquote&&H.includes("	")&&(H=J2(H,zt,this.rules)),I=H),J&&o.blankLine.test(B))do e=e.slice(B.length+1),B=Zr(e);while(e&&o.blankLine.test(B));else if(e){let Lt=o.nextBulletRegex(zt),D=o.hrRegex(zt),U=o.fencesBeginRegex(zt),nt=(a?o.pedanticHeadingBeginRegex:o.headingBeginRegex)(zt),Z=o.htmlBeginRegex(zt),Ht=o.blockquoteBeginRegex(zt),bt=!1,tt=a?-2:-1,pt=0,Wt=0,Qe=!1,Ao=!0,Eo=0,_o="";for(;e;){let tn=Zr(e);if(B=a?tn.replace(o.listReplaceNesting,"  "):tn,Lt.test(B)||Ht.test(B)||U.test(B)||nt.test(B)||Z.test(B)||D.test(B))break;let vi=a?B:Kr(B,0,o),Ri=vi.search(o.nonSpaceChar);if(Ri>=zt||o.blankLine.test(B))I+=`
`+vi.slice(zt),bt=!1;else{if(J)break;let re=h&&o.tableDelimiterRow.test(B);if(!a&&!bt){let Vt=!1,fe="";for(let Ot of I.slice(Eo).split(`
`)){if(_o=su(_o,Ot,this.rules),tt===-2)continue;let At=Ot.search(o.nonSpaceChar),Mi=(tt===-1||Wt<0)&&!Ao;if(Ao=At<0,Eo+=Ot.length+1,fe&&(At<0||At>=tt)){fe=su(fe,Ot.slice(tt),this.rules);continue}if(fe="",re&&At<0&&tt>0&&!pt){Vt=!0;continue}if(Vt&&At>=tt+4)continue;if(Vt=!1,At<0){tt=-1;continue}let jt=Ot.slice(At);if(re&&(Wt=-1),tt>=0){let te=Wt>=0?Wt:tt;if(At>=te+4||Gr(jt,o,re)||re&&o.blockquoteListItemStart.test(jt)&&!o.listInterruptsParagraph.test(jt)||At>=tt&&Wt===tt&&lu(jt,o)||Qe&&At>=te&&jt[0]===">"&&lu(jt.replace(o.blockquoteSetextReplace2,""),o))continue}tt=-1;let Qt=re?rs(Ot,W+zt):Ot,[Se,Re]=Qt.includes("	")?[Qt,At]:au(Qt,D,this.rules),Oe=Se.search(o.nonSpaceChar);if(Oe<0)continue;let Le=Se.slice(Oe);if(Oe<4&&Gr(Le,o,re)){tt=Qt.length-Le.length;let te=Qt.indexOf(">");re&&te>=0&&te<tt&&(tt=te),pt=Se===Qt?tt+4:0,Wt=Re,Qe=te===Re&&Qt.lastIndexOf(">",tt)===te,(Mi&&jt[0]!==">"&&!o.listInterruptsParagraph.test(jt)||i.def.test(Le)||re&&(Qt.includes("|")||Qt.includes(">")))&&(Wt=-1)}else if(re&&Se!==Qt&&!o.blockquoteStart.test(Qt)){if(Le[0]==="<"){let te=Se+I.slice(Eo-1);i.html.exec(te)?.[0]===te&&(fe="?")}else fe=o.blockquoteFenceOpen.exec(Se)?.[1]??"";tt=Qt.length-Se.length,pt=0,Vt=!0}else Oe<4&&"`~<".includes(Le[0])&&(tt=-2)}if(fe||_o&&_o!=="?")break;if(o.onlyMarkers.test(H)&&(T?T.depth<2:i0(this))){let Ot=Ko(I),At=2*I.length+100,Mi=T?0:hu.get(s)??2e4,jt=T??{left:At+Mi-N,depth:0};if(Ot.length<=jt.left){let Qt=t0(this.lexer,Ot,jt,R||re||h&&uu(Ot,o)?Se=>R?.has(Ot.length-Se)?-1:W+zt:void 0);if(T||(N=At-Math.max(jt.left-Mi,0),jt.left<Mi&&hu.set(s,Math.max(jt.left,0))),!Qt){G=!!re&&Ot.includes("	");break}}}Vt&&(tt=-1)}let ct=H;if(!a&&!I.includes(`
`)&&!H.includes("	")&&([ct]=au(H,D,this.rules),o.blankLine.test(ct)))break;let Ki=!bt&&ct.replace(o.tabCharGlobal,"    ").search(o.nonSpaceChar)>=4;if(!bt){if(Ki&&tt<0||U.test(ct)||nt.test(ct)||Z.test(ct)||D.test(ct))break;if(!a){let Vt=H.replace(o.nestedContainerMarkers,"");if(i.fences.test(Vt)||i.heading.test(Vt)||i.hr.test(Vt))break}}let kt=!a&&o.listSetextUnderline.test(B)&&(Ki||bt||!B.includes("	")&&i.lheading.test(`${H}
${B}`)),Oi=vi.slice(Ri),se=kt?" ".repeat(Ki?pt:tt>=0&&!pt?0:4)+B.trimStart():B;if(re)(R??=new Set).add(I.length+1),se=B.trimStart();else if(tt>=0&&!pt&&Wt>=0&&Ri>=4&&Wt+4<=Ri+zt)se=!l&&tt>Wt&&Gr(Oi,o)?Oi:" ".repeat(Math.max(Wt+4,tt>Wt?Ri:0))+Oi;else{let Vt=!a&&!bt&&vi.startsWith("    ")?i.list.exec(H):null;if(Vt?.[2]){let fe=Vt[1].length,Ot=Kr(Vt[2],fe,o),At=Ot.search(o.nonSpaceChar);At>0&&At<=4&&!o.nestedBlockMarker.test(Ot.slice(At))&&Ri>=fe+At&&o.listInterruptsParagraph.test(vi.slice(fe+At))&&(se=`    ${vi}`)}Gr(Oi,o)||(Wt=-1)}I+=`
`+se,Eo=I.length+1,bt=!0}J=o.blankLine.test(B),e=e.slice(tn.length+1),H=vi.slice(zt)}}let Lo=F.slice(0,F.length-e.length);if(v.loose||(v.loose=$,$=o.doubleBlankLine.test(Lo)),R||G||h&&uu(I,o)){let Lt=v.items.length;E[Lt]=D=>R?.has(v.items[Lt].text.length-D)?-1:W+zt}v.items.push({type:"list_item",raw:Lo,task:!!l&&o.listIsTask.test(I),loose:!1,text:I,tokens:[]}),S&&k.push(zt)}let z=v.items.at(-1);if(z)z.raw=Ko(z.raw),z.text=Ko(z.text);else return;if(v.raw=Ko(p.slice(0,p.length-e.length)),T&&e)return v;let M=[];for(let I=T?v.items.length-1:0;I<v.items.length;I++){let R=v.items[I];r.top=!1,M.push(s.length),r.lineColumn=E[I];try{du(r,R.text.length),R.tokens=this.lexer.blockTokens(R.text,[])}finally{r.lineColumn=m,r.top=C}if(T)return v;if(S&&R.raw.includes("	")&&R.tokens.some(N=>N.type==="code")&&Q2(R.tokens,R.text,R.raw,k[I],o),!v.loose){for(let N of R.tokens)if(N.type==="space"&&o.anyLine.test(N.raw)){v.loose=!0;break}}}for(let I=0;I<v.items.length;I++){let R=v.items[I],N=R.tokens[0];if(R.task&&(N?.type==="text"||N?.type==="paragraph")){R.text=R.text.replace(o.listReplaceTask,""),N.raw=N.raw.replace(o.listReplaceTask,""),N.text=N.text.replace(o.listReplaceTask,"");for(let W=M[I];W<s.length;W++)if(s[W].tokens===N.tokens){s[W].src=s[W].src.replace(o.listReplaceTask,"");break}let G=o.listTaskCheckbox.exec(R.raw);if(G){let W={type:"checkbox",raw:G[0]+" ",checked:G[0][1]==="x"||G[0][1]==="X"};R.checked=W.checked,v.loose?N.tokens?(N.raw=W.raw+N.raw,N.text=W.raw+N.text,N.tokens.unshift(W)):R.tokens.unshift({type:"paragraph",raw:W.raw,text:W.raw,tokens:[W]}):R.tokens.unshift(W)}}else R.task&&(R.task=!1);if(v.loose){R.loose=!0;for(let G of R.tokens)G.type==="text"&&(G.type="paragraph")}}return v}}html(e){let i=this.rules.block.html.exec(e);if(i){let o=this.lexer.state.lastToken?.type;if(!this.options.pedantic&&(o==="paragraph"||o==="text"||o==="def")&&!this.rules.other.htmlBeginRegex(4).test(e))return;let n=tu(i[0]),r=n===i[0]?n:n+`
`;return{type:"html",block:!0,raw:n,pre:i[1]==="pre"||i[1]==="script"||i[1]==="style",text:r}}}def(e){let i=this.rules.block.def.exec(e);if(i){if(!this.rules.other.startAngleBracket.test(i[2])&&eu(i[2],"()")!==-1)return;let o=ns(i[1],this.options.pedantic),n=i[2]?i[2].replace(this.rules.other.hrefBrackets,"$1").replace(this.rules.inline.anyPunctuation,"$1"):"",r=i[3]?i[3].substring(1,i[3].length-1).replace(this.rules.inline.anyPunctuation,"$1"):i[3];return{type:"def",tag:o,raw:di(i[0],`
`),href:n,title:r}}}table(e){let{block:i,other:o}=this.rules,n;if(this.options.gfm&&!this.options.pedantic){let p=e.includes(`
`)&&o.tableHeader.exec(e);if(!p)return;if(n=Jr(p,this.rules),!n||Qr(e,this.lexer?.state)){this.lexer&&(this.lexer.state.rejectedTable=p[0]);return}}let r=i.table.exec(e);if(!r||(n??=Jr(r,this.rules),!n))return;let[s,a]=n,l=r[3]&&o.tableContent.test(r[3])?r[3].replace(o.tableRowBlankLine,"").split(`
`):[],h=a.map(p=>o.tableAlignRight.test(p)?"right":o.tableAlignCenter.test(p)?"center":o.tableAlignLeft.test(p)?"left":null),d=(p,b)=>p.map((w,v)=>({text:w,tokens:this.lexer.inline(w),header:b,align:h[v]}));return{type:"table",raw:di(r[0],`
`),header:d(s,!0),align:h,rows:l.map(p=>d(Za(p,s.length),!1))}}lheading(e){let{block:i,other:o}=this.rules,n=(!this.options.pedantic&&this.lexer?.state.lastToken?.type==="def"?i.lheadingAfterDef:i.lheading).exec(e);if(n){if(this.options.gfm&&!this.options.pedantic&&o.tableDelimiter.test(n[1]))for(let s=0,a;(a=n[1].indexOf(`
`,s))>=0;s=a+1){let l=o.tableHeader.exec(n[1].slice(s));if(l&&!Qr(e.slice(s),this.lexer?.state)){if(Jr(l,this.rules)){this.lexer&&(this.lexer.state.lheadingTableStop=e.length-s);return}break}}let r=n[1].trim();return!this.options.pedantic&&r.includes(`
`)&&(r=r.replace(o.setextContinuationIndent,`
`)),{type:"heading",raw:di(n[0],`
`),depth:n[2].charAt(0)==="="?1:2,text:r,tokens:this.lexer.inline(r)}}}paragraph(e){let{block:i,other:o}=this.rules,n=this.lexer.state.rejectedTable,r=(n&&e.startsWith(n)?Nf(i.paragraph):i.paragraph).exec(e);if(r){let s=r[1].endsWith(`
`)?r[1].slice(0,-1):r[1],a=s.indexOf(`
`)===-1&&s.charCodeAt(0)>32?s:s.replace(o.leadingSpaceTabGlobal,"");return{type:"paragraph",raw:r[0],text:a,tokens:this.lexer.inline(a)}}}text(e){let{block:i,other:o}=this.rules,n=i.text.exec(e);if(n){let r=this.lexer?.state,s=this.options.gfm&&!this.options.pedantic,a=o.textIndentedContinuation.exec(e.slice(n[0].length))?.[0]??"",l=n[0]+a;if(a&&s){let d=l.lastIndexOf(`
`),p=e.slice(d+1);Jr(o.tableHeader.exec(p),this.rules)&&!Qr(p,r)&&(l=l.slice(0,d))}let h=l;return s&&(a||Qr(e,r)||r?.lastToken?.type==="text"&&(r.inBlockquote||i.code.test(l)))?h=l.replace(o.leadingSpaceTabGlobal,""):a&&(h=n[0]+a.replace(o.codeRemoveIndent,"")),{type:"text",raw:l,text:h,tokens:this.lexer.inline(h)}}}escape(e){if(e.charCodeAt(0)!==92)return;let i=this.rules.inline.escape.exec(e);if(i)return{type:"escape",raw:i[0],text:i[1]}}tag(e){if(e.charCodeAt(0)!==60)return;if(this.rules.inline.tag===pl){let o=Wu(this,e);if(o&&!dl(o,o.src.length-e.length))return}let i=this.rules.inline.tag.exec(e);if(i)return!this.lexer.state.inLink&&this.rules.other.startATag.test(i[0])?this.lexer.state.inLink=!0:this.lexer.state.inLink&&this.rules.other.endATag.test(i[0])&&(this.lexer.state.inLink=!1),!this.lexer.state.inRawBlock&&this.rules.other.startPreScriptTag.test(i[0])?this.lexer.state.inRawBlock=!0:this.lexer.state.inRawBlock&&this.rules.other.endPreScriptTag.test(i[0])&&(this.lexer.state.inRawBlock=!1),{type:"html",raw:i[0],inLink:this.lexer.state.inLink,inRawBlock:this.lexer.state.inRawBlock,block:!1,text:i[0]}}link(e){if(this.lexer.state.linkParenPossible===!1)return;let i=e.charCodeAt(0);if(i!==91&&i!==33)return;let o=this.rules.inline.link.exec(e);if(o){let n=o[0].charAt(0)==="!"?2:1;if(!this.options.pedantic&&cu(e,o[1],n,this.rules,this))return;let r=o[2];if(!this.options.pedantic&&this.rules.other.startAngleBracket.test(r)){if(!this.rules.other.endAngleBracket.test(r))return;let h=di(r.slice(0,-1),"\\");if((r.length-h.length)%2===0)return}else{let h=eu(o[2],"()");if(h===-2)return;if(h>-1){let d=(o[0].charAt(0)==="!"?5:4)+o[1].length+h;o[2]=o[2].substring(0,h),o[0]=o[0].substring(0,d).trim(),o[3]=""}}let s=di(o[0].slice(0,-1),"\\");if((o[0].length-s.length)%2===0)return;let a=o[2],l="";if(this.options.pedantic){let h=this.rules.other.pedanticHrefTitle.exec(a);h&&(a=h[1],l=h[3])}else l=o[3]?o[3].slice(1,-1):"";return this.options.pedantic&&(a=a.trim()),this.rules.other.startAngleBracket.test(a)&&(this.options.pedantic&&!this.rules.other.endAngleBracket.test(r.trim())?a=a.slice(1):a=a.slice(1,-1)),ru(o,{href:a&&a.replace(this.rules.inline.anyPunctuation,"$1"),title:l&&l.replace(this.rules.inline.anyPunctuation,"$1")},o[0],this.lexer,this.rules)}}reflink(e,i){let o=e.charCodeAt(0);if(o!==91&&o!==33)return;let n;if((n=this.rules.inline.reflink.exec(e))||(n=this.rules.inline.nolink.exec(e))){let r=n[0].charAt(0)==="!"?2:1;if(!this.options.pedantic&&cu(e,n[1],r,this.rules,this))return;let s=i[ns(n[2]||n[1],this.options.pedantic)];if(!s){let a=n[0].charAt(0);return this.lexer.state.inRawBlock?{type:"text",raw:a,text:a,escaped:!0}:{type:"text",raw:a,text:a}}return ru(n,s,n[0],this.lexer,this.rules)}}emStrong(e,i,o=""){let n=e[0];if(n!=="*"&&n!=="_")return;let r=i.length-e.length,s=Uu(this,i,n);if(s<=r)return;let a=this.rules.inline.emStrongLDelim.exec(e);if(!a||!a[1]&&!a[2]&&!a[3]&&!a[4])return;let l=o===n,h=r;for(;!this.options.pedantic&&h>0&&i[h-1]===n;)h--;let d=[...i.slice(Math.max(0,h-2),h)].at(-1)??"",p=d==="*"||d==="_"||this.rules.inline.punctuation.test(d);h<r&&(o=d);let b=h<r?p:o==="*"||o==="_"||this.rules.inline.punctuation.test(o);if(a[4]&&this.rules.other.unicodeAlphaNumeric.test(o))return;let w=a[1]||a[3]||"";if(!w||!o||b){let v=[...a[0]].length-1,_,m,C=v,T=0,E=0,$=0,S=0,k=n==="*"?"_":"*",z=r-h+v,M=!this.options.pedantic&&!!d.trim()&&(!!w||n==="*"&&!p),I=n==="*"?this.rules.inline.emStrongRDelimAst:this.rules.inline.emStrongRDelimUnd,R=r+v;if(s<R)return;i=i.slice(-1*e.length+v);let N=s-R;for(I.lastIndex=0;(a=I.exec(i))!==null&&!(a.index>N);){if(_=a[1]||a[2]||a[3]||a[4]||a[5]||a[6],!_)continue;m=[..._].length;let G=m>C-v,W=m<=E&&!!(($+m)%3||!($%3||m%3));if(W){for(;S<a.index&&i[S]!==k;)S++;W=S>=a.index}if(a[3]||a[4]){C+=m;continue}else if((a[5]||a[6]||M&&G)&&z%3&&!((z+m)%3)){if(l&&(a[5]||a[6]))break;W?(T-=m,E-=m):(T+=m,!this.options.pedantic&&(a[5]||a[6])&&(E+=m,$=m));continue}if(W&&C<=m){if(m!==E||I.lastIndex>N)break;E=0,T-=m,N=i.indexOf(n,I.lastIndex);continue}if(C-=m,G&&(E=0),C>0)continue;m=Math.min(m,m+C+T);let F=[...a[0]][0].length,ot=e.slice(0,v+a.index+F+m);if(Math.min(v,m)%2){let H=ot.slice(1,-1);return{type:"em",raw:ot,text:H,tokens:this.lexer.inlineTokens(H)}}let mt=ot.slice(2,-2);return{type:"strong",raw:ot,text:mt,tokens:this.lexer.inlineTokens(mt)}}}}codespan(e){if(e.charCodeAt(0)!==96)return;let i=this.rules.inline.code===Xu?Y2(this,e):void 0,o=i?ul(e,0):0;if(i?.unclosed?.has(o))return;let n=this.rules.inline.code.exec(e);if(!n){i&&(i.unclosed??=new Set).add(o);return}let r=n[2].replace(this.rules.other.newLineCharGlobal," "),s=this.rules.other.nonSpaceChar.test(r),a=this.rules.other.startingSpaceChar.test(r)&&this.rules.other.endingSpaceChar.test(r);return s&&a&&(r=r.substring(1,r.length-1)),{type:"codespan",raw:n[0],text:r}}br(e){let i=e.charCodeAt(0);if(i!==32&&i!==92&&i!==10)return;let o=this.rules.inline.br.exec(e);if(o)return{type:"br",raw:o[0]}}del(e,i,o=""){if(e.charCodeAt(0)!==126)return;let n=i.length-e.length,r=Hu(this,i);if(r<=n)return;let s=this.rules.inline.delLDelim.exec(e);if(s&&(!s[1]||!o||o==="*"||o==="_"||n>0&&i[n-1]==="_"||this.rules.inline.punctuation.test(o))){let a=[...s[0]].length-1,l,h,d=a,p=this.rules.inline.delRDelim,b=n+a;if(r<b)return;i=i.slice(-1*e.length+a);let w=r-b;for(p.lastIndex=0;(s=p.exec(i))!==null&&!(s.index>w);){if(l=s[1]||s[2]||s[3]||s[4]||s[5]||s[6],!l||(h=[...l].length,h!==a))continue;if(s[3]||s[4]){d+=h;continue}if(d-=h,d>0)continue;h=Math.min(h,h+d);let v=[...s[0]][0].length,_=e.slice(0,a+s.index+v+h),m=_.slice(a,-a);return{type:"del",raw:_,text:m,tokens:this.lexer.inlineTokens(m)}}}}autolink(e){if(e.charCodeAt(0)!==60)return;let i=this.rules.inline.autolink.exec(e);if(i){let o,n;return i[2]==="@"?(o=i[1],n="mailto:"+o):(o=i[1],n=o),{type:"link",raw:i[0],text:o,href:n,autolink:!0,tokens:[{type:"text",raw:o,text:o}]}}}url(e){let i;if(i=this.rules.inline.url.exec(e)){let o=i[2]==="@",n=o?i[0]:i[0].slice(0,H2(i[0])),r=!i[1]&&n.includes("\\")?n.replace(this.rules.inline.anyPunctuation,"$1"):n,s=r;return o?s="mailto:"+r:i[1]==="www."&&(s="http://"+r),{type:"link",raw:n,text:r,href:s,autolink:!0,tokens:[{type:"text",raw:r,text:r}]}}}inlineText(e){return Gu(e,this.rules.inline.text,this.lexer.state.inRawBlock)}},{prototype:Ie}=ne,Ga={space:Ie.space,code:Ie.code,fences:Ie.fences,heading:Ie.heading,hr:Ie.hr,blockquote:Ie.blockquote,list:Ie.list,html:Ie.html,def:Ie.def,table:Ie.table,lheading:Ie.lheading,paragraph:Ie.paragraph,text:Ie.text},as={};pu=9,mu=10,Bn=32,fu=33,o0=35,Nn=42,n0=43,gu=45,r0=48,s0=57,ts=60,a0=62,l0=70,c0=72,es=91,bu=92,Va=95,wu=96,h0=102,d0=104,u0=109,p0=119,m0=120,is=126,f0={...Co.normal},g0={...Co.gfm},b0={...Co.pedantic},w0={...Ce.normal},v0={...Ce.gfm},y0={...Ce.breaks},x0={...Ce.pedantic},k0=Ce.normal.blockSkip,St={...Ga,emStrong:ne.prototype.emStrong,del:ne.prototype.del,escape:ne.prototype.escape,tag:ne.prototype.tag,link:ne.prototype.link,reflink:ne.prototype.reflink,codespan:ne.prototype.codespan,br:ne.prototype.br,autolink:ne.prototype.autolink,url:ne.prototype.url,inlineText:ne.prototype.inlineText};ja=new WeakSet;me=class{tokens;options;state;inlineQueue;tokenizer;#t;#e=!1;constructor(t){this.tokens=[],this.tokens.links=Object.create(null),this.options=t||$i,this.options.tokenizer=this.options.tokenizer||new ne,this.tokenizer=this.options.tokenizer,this.tokenizer.options=this.options,this.tokenizer.lexer=this,this.inlineQueue=[],this.state={inLink:!1,inRawBlock:!1,linkEmitted:!1,linkParenPossible:!0,top:!0,inBlockquote:!1};let e={other:it,block:Co.normal,inline:Ce.normal};this.options.pedantic?(e.block=Co.pedantic,e.inline=Ce.pedantic):this.options.gfm&&(e.block=Co.gfm,this.options.breaks?e.inline=Ce.breaks:e.inline=Ce.gfm),this.tokenizer.rules=e}#i(t,e){let i=t===this.#t?this.#e:t.raw.endsWith(`
`);t.raw+=(i?"":`
`)+e,this.#t=t,this.#e=e.length>0?e.endsWith(`
`):!0}static get rules(){return{block:Co,inline:Ce}}static lex(t,e){return vu(t,!1,e)}static lexInline(t,e){return vu(t,!0,e)}lex(t){t.includes("\r")&&(t=t.replace(it.carriageReturn,`
`)),this.blockTokens(t,this.tokens);for(let e=0;e<this.inlineQueue.length;e++){let i=this.inlineQueue[e];this.state.inRawBlock=!1,this.state.inLink=!1,this.inlineTokens(i.src,i.tokens)}return this.inlineQueue=[],this.tokens}blockTokens(t,e=[],i=!1){let o=this.tokenizer;o.lexer=this;let n=this.state.lastToken,r=this.state.top,s=this.options.pedantic;s&&(t=t.replace(it.tabCharGlobal,"    ").replace(it.spaceLine,""));let a=!1,l=0,h=1/0,d,p=this.options.gfm&&!s,b=p&&o.paragraph===St.paragraph,w=o.rules.block,v=s?b0:this.options.gfm?g0:f0,_=w.newline===v.newline&&w.code===v.code&&w.fences===v.fences&&w.heading===v.heading&&w.hr===v.hr&&w.blockquote===v.blockquote&&w.list===v.list&&w.html===v.html&&w.def===v.def&&w.table===v.table&&w.lheading===v.lheading&&w.lheadingAfterDef===v.lheadingAfterDef&&w.text===v.text&&o.space===St.space&&o.code===St.code&&o.fences===St.fences&&o.heading===St.heading&&o.hr===St.hr&&o.blockquote===St.blockquote&&o.list===St.list&&o.html===St.html&&o.def===St.def&&o.table===St.table&&o.lheading===St.lheading;for(;t;){if(t.length<h)h=t.length;else{this.#o(t.charCodeAt(0));break}this.state.lastToken=e.at(-1);let m;if(this.options.extensions?.block?.some(k=>(m=k.call({lexer:this},t,e))?(t=t.substring(m.raw.length),e.push(m),a=!1,!0):!1))continue;let C=0,T=0,E=0;if(_)if(T=t.charCodeAt(0),T===Bn){for(C=1;C<4&&t.charCodeAt(C)===Bn;)C++;E=C<4?t.charCodeAt(C):Bn}else E=T;if((!_||T===mu||T===Bn||T===pu)&&(m=o.space(t))){t=t.substring(m.raw.length);let k=e.at(-1);m.raw.length===1&&k!==void 0?(k.raw+=m.raw,k===this.#t&&(this.#e=m.raw===`
`)):(e.push(m),a=!1);continue}if((!_||C===4||E===pu)&&(m=o.code(t))){t=t.substring(m.raw.length);let k=e.at(-1);k?.type==="paragraph"||k?.type==="text"?(this.#i(k,m.raw),k.text+=`
`+di(m.text,`
`).replace(it.leadingSpaceTabGlobal,""),this.inlineQueue.at(-1).src=k.text,a&&m.raw.includes(`
`)&&it.lheadingContInterrupt.test(m.raw)&&(a=!1)):(e.push(m),a=!1);continue}if((!_||!s&&C<4&&(E===wu||E===is))&&(m=o.fences(t))){t=t.substring(m.raw.length),e.push(m),a=!1;continue}if((!_||C<4&&E===o0)&&(m=o.heading(t))){t=t.substring(m.raw.length),e.push(m),a=!1;continue}if((!_||C<4&&(E===gu||E===Va||E===Nn))&&(m=o.hr(t))){t=t.substring(m.raw.length),e.push(m),a=!1;continue}if((!_||C<4&&E===a0)&&(m=o.blockquote(t))){t=t.substring(m.raw.length),e.push(m),a=!1;continue}if((!_||C<4&&(E===Nn||E===n0||E===gu||E>=r0&&E<=s0))&&(m=o.list(t))){t=t.substring(m.raw.length),e.push(m),a=!1;continue}if((!_||(s?C===4||E===ts:C<4&&E===ts))&&(m=o.html(t))){t=t.substring(m.raw.length),e.push(m),a=!1;continue}if((!_||(s?C===4||E===es:C<4&&E===es))&&(m=o.def(t))){t=t.substring(m.raw.length);let k=e.at(-1);k?.type==="paragraph"||k?.type==="text"?(this.#i(k,m.raw),k.text+=`
`+m.raw.replace(it.leadingSpaceTabGlobal,""),this.inlineQueue.at(-1).src=k.text,a&&m.raw.includes(`
`)&&it.lheadingContInterrupt.test(m.raw)&&(a=!1)):(this.tokens.links[m.tag]||(this.tokens.links[m.tag]={href:m.href,title:m.title}),e.push(m),a=!1);continue}let $;if((!_||p&&($=t.indexOf(`
`)!==-1))&&(m=o.table(t))){t=t.substring(m.raw.length),e.push(m),a=!1;continue}if(a&&t.length<l&&(a=!1,l=0),!a&&(!_||($??t.indexOf(`
`)!==-1))){if(m=o.lheading(t)){t=t.substring(m.raw.length),e.push(m),l=0;continue}this.state.lheadingTableStop?(l=this.state.lheadingTableStop,this.state.lheadingTableStop=void 0):l=0}let S=t;if(this.options.extensions?.startBlock){let k=1/0,z=t.slice(1),M;this.options.extensions.startBlock.forEach(I=>{M=I.call({lexer:this},z),typeof M=="number"&&M>=0&&(k=Math.min(k,M))}),k<1/0&&k>=0&&(S=t.substring(0,k+1))}if(this.state.top&&(m=o.paragraph(S))){let k=e.at(-1);(i||k===d&&b)&&k?.type==="paragraph"?(this.#i(k,m.raw),k.text+=`
`+m.text,this.inlineQueue.pop(),this.inlineQueue.at(-1).src=k.text,d=k):(e.push(m),d=m),i=S.length!==t.length,t=t.substring(m.raw.length),a=!1;continue}if(m=o.text(t)){t=t.substring(m.raw.length),t.indexOf(`
`,1)!==-1&&!s&&_&&o.text===St.text&&(a?it.lheadingLineInterrupt.test(m.raw)&&(a=!1):!it.lheadingStartBlocker.test(m.raw)&&!it.lheadingLineInterrupt.test(m.raw)&&(a=!0));let k=e.at(-1);k?.type==="text"?(this.#i(k,m.raw),k.text+=`
`+m.text,this.inlineQueue.pop(),this.inlineQueue.at(-1).src=k.text):e.push(m);continue}if(t){this.#o(t.charCodeAt(0));break}}return this.state.top=r,this.state.rejectedTable=void 0,this.state.lastToken=n,e}inline(t,e=[]){return this.inlineQueue.push({src:t,tokens:e}),e}#r(t){if(!t.includes("["))return!1;let e=this.tokenizer.rules.inline.link;for(let i of t.matchAll(this.tokenizer.rules.inline.blockSkip))if(e.test(i[0])&&t.charAt(i.index-1)!=="!")return!0;for(let i of t.matchAll(this.tokenizer.rules.inline.reflinkSearch)){let o=i[0],n=o.lastIndexOf("[");if(!(o.charAt(0)==="!"||!Object.hasOwn(this.tokens.links,ns(o.slice(n+1,-1),this.options.pedantic)))&&!(n>1&&this.#r(o.slice(1,n-1))))return!0}return!1}inlineTokens(t,e=[]){this.tokenizer.lexer=this;let i=this.state.linkParenPossible;this.state.linkParenPossible=t.includes(")");try{return this.#a(t,e)}finally{this.state.linkParenPossible=i}}#a(t,e){let i=t.includes("*")||t.includes("_")||t.includes("~"),o=t.indexOf("<"),n=o!==-1&&t.indexOf("<",o+1)!==-1?{src:t,currentSrc:t}:void 0,r=t.includes("\\`")?{currentSrc:t}:void 0,s=this.tokenizer,a=s.emStrong===St.emStrong&&s.del===St.del,l=a&&s.escape===St.escape&&s.tag===St.tag&&s.link===St.link&&s.reflink===St.reflink&&s.codespan===St.codespan&&s.br===St.br&&s.autolink===St.autolink,h=s.rules.inline,d=this.options.pedantic?x0:this.options.gfm?this.options.breaks?y0:v0:w0,p=l&&h.escape===d.escape&&h.tag===d.tag&&h.link===d.link&&h.reflink===d.reflink&&h.nolink===d.nolink&&h.emStrongLDelim===d.emStrongLDelim&&h.code===d.code&&h.br===d.br&&h.delLDelim===d.delLDelim&&h.autolink===d.autolink,b=i||this.options.hooks?.emStrongMask||!a||h.emStrongLDelim!==d.emStrongLDelim||h.delLDelim!==d.delLDelim?this.#c(t,r!==void 0,n):t;if(!i&&!n&&!r)return this.#s(t,b,e,!1,p);let w=i&&p&&!this.options.extensions?.inline?.length&&s.url===St.url&&s.inlineText===St.inlineText;W2(s,i?b:void 0,n,r);try{return this.#s(t,b,e,w,p,n,r)}finally{V2(s)}}#n(t,e){let i=t.at(-1);i?.type==="text"&&!!i.escaped===this.state.inRawBlock?(i.raw+=e,i.text+=e):t.push({type:"text",raw:e,text:e,escaped:this.state.inRawBlock})}#s(t,e,i,o,n,r,s){let a=this.tokenizer,l=a.url===St.url&&a.inlineText===St.inlineText&&D2(a.rules.inline),h=t.length,d=l&&t.includes("@")?t.matchAll(l.bare):void 0,p=d?.next().value,b=!1,w="",v=1/0,_=-1;for(;t;){if(r&&(r.currentSrc=t),s&&(s.currentSrc=t),t.length<v)v=t.length;else{this.#o(t.charCodeAt(0));break}b||(w=""),b=!1;let m;if(this.options.extensions?.inline?.some(S=>(m=S.call({lexer:this},t,i))?(t=t.substring(m.raw.length),i.push(m),!0):!1))continue;let C=t.charCodeAt(0);if((!n||C===bu)&&(m=a.escape(t))){t=t.substring(m.raw.length),i.push(m);continue}if((!n||C===ts)&&(m=a.tag(t))){t=t.substring(m.raw.length),i.push(m);continue}if((!n||C===es||C===fu)&&(m=a.link(t))){t=t.substring(m.raw.length),i.push(m);continue}if((!n||C===es||C===fu)&&(m=a.reflink(t,this.tokens.links))){t=t.substring(m.raw.length);let S=i.at(-1);m.type==="text"&&S?.type==="text"&&!!S.escaped==!!m.escaped?(S.raw+=m.raw,S.text+=m.text):i.push(m);continue}if(o&&(C===Nn||C===Va)){let S=C===Nn?"*":"_",k=e.length-t.length,z=Uu(a,e,S);if(z<=k||k>=_){let M=!1;if(S==="_"&&d&&!this.state.inLink){for(;p&&p.index+p[0].length<=k;)p=d.next().value;M=!!p&&p.index+p[1].length<=k}if(!M){let I=1;for(;I<t.length&&t.charCodeAt(I)===C;)I++;if(z<=k){this.#n(i,t.substring(0,I)),t=t.substring(I),w=S,b=!0;continue}if(_=k+I,I>2){let R=j2(a,e,S,k+I),N=I-R;if(N>0){this.#n(i,t.slice(0,N)),t=t.slice(N),S!=="_"&&(w=S),b=!0;continue}}}}}else if(o&&C===is){let S=e.length-t.length;if(Hu(a,e)<=S){let k=1;for(;k<t.length&&t.charCodeAt(k)===is;)k++;this.#n(i,t.substring(0,k)),t=t.substring(k),w="~",b=!0;continue}}if((!n||C===Nn||C===Va)&&(m=a.emStrong(t,e,w))){t=t.substring(m.raw.length),i.push(m);continue}if((!n||C===wu)&&(m=a.codespan(t))){t=t.substring(m.raw.length),i.push(m);continue}if((!n||C===Bn||C===bu||C===mu)&&(m=a.br(t))){t=t.substring(m.raw.length),i.push(m);continue}if((!n||C===is)&&(m=a.del(t,e,w))){t=t.substring(m.raw.length),i.push(m);continue}if((!n||C===ts)&&(m=a.autolink(t))){t=t.substring(m.raw.length),i.push(m);continue}let T=1/0,E=1/0;if(d&&!this.state.inLink){let S=h-t.length;for(;p&&p.index+p[0].length<=S;)p=d.next().value;p&&(T=p.index+p[1].length-S,E=p.index+p[0].length-S)}if(!this.state.inLink&&(!l||T<=0||(C===d0||C===c0||C===h0||C===l0||C===p0||C===u0||C===m0)&&l.urlStart.test(t))&&(m=a.url(t))){t=t.substring(m.raw.length),i.push(m);continue}let $=t;if(this.options.extensions?.startInline){let S=1/0,k=t.slice(1),z;this.options.extensions.startInline.forEach(M=>{z=M.call({lexer:this},k),typeof z=="number"&&z>=0&&(S=Math.min(S,z))}),S<1/0&&S>=0&&($=t.substring(0,S+1))}if(T>0&&E<$.length&&($=$.slice(0,T)),m=l?Gu($,l.text,this.state.inRawBlock):a.inlineText($),m){if(t=t.substring(m.raw.length),m.raw.slice(-1)!=="_"){let k=m.raw,z=k.charCodeAt(k.length-1);w=z>=56320&&z<=57343&&k.length>=2&&k.charCodeAt(k.length-2)>=55296&&k.charCodeAt(k.length-2)<=56319?k.slice(-2):k.slice(-1)}b=!0;let S=i.at(-1);S?.type==="text"&&!!S.escaped==!!m.escaped?(S.raw+=m.raw,S.text+=m.text):i.push(m);continue}if(t){this.#o(t.charCodeAt(0));break}}return i}#l(t,e,i){let{blockSkip:o,tag:n,autolink:r}=this.tokenizer.rules.inline,s=n===pl,a=r===Yu,l=i&&t!==e,h="",d=0,p;for(o.lastIndex=0;p=o.exec(t);){let b=p.index+(p[2]?p[2].length:0),w=p.index+p[0].length,v=p.groups?.b;if(v&&e[w-v.length-1]==="`"){o.lastIndex=b+v.length;continue}if(t.charAt(b)==="<"){let _=!s||!i||dl(i,b),m=!a||!i||p[0]!=="<"||l&&(i.lastGt??=e.lastIndexOf(">"))>b;if(!_&&!m){o.lastIndex=b+1;continue}let C=e.slice(b),T=_&&n.exec(C)||m&&r.exec(C);if(!T){o.lastIndex=b+1;continue}w=b+T[0].length,o.lastIndex=w}h+=t.slice(d,b)+"["+"a".repeat(w-b-2)+"]",d=w}return h+t.slice(d)}#c(t,e,i){let o=t;if(C0(this.tokens.links)&&t.includes("[")){let s=this.tokenizer.rules.inline.reflinkSearch,a=l=>{let h="",d=0,p,b=s.lastIndex;for(s.lastIndex=0;p=s.exec(l);){let w=p[0],v=p.index+(w.charAt(0)==="!"?1:0),_=0;for(;l[v-_-1]==="\\";)_++;if(_%2===1){s.lastIndex=v+1;continue}let m=w.lastIndexOf("[");if(!Object.hasOwn(this.tokens.links,ns(w.slice(m+1,-1),this.options.pedantic)))continue;let C="["+"a".repeat(w.length-2)+"]";if(m>1&&w.charAt(0)!=="!"){let T=w.slice(1,m-1),E=s.lastIndex;s.lastIndex=0;let $=this.#r(T);s.lastIndex=E,$&&(C="["+a(T)+"]["+"a".repeat(w.length-m-2)+"]",s.lastIndex=E)}h+=l.slice(d,p.index)+C,d=p.index+w.length}return s.lastIndex=b,h+l.slice(d)};o=a(o)}let n=this.tokenizer.rules.inline,{anyPunctuationOutsideCode:r}=n;return e&&r===nu?o=S0(o):(r!==nu||o.includes("\\")||o.includes("`"))&&(o=o.replace(r,(s,a,l)=>l?"+".repeat(s.length):a?a+s.slice(a.length,-a.length).replaceAll("`","+")+a:s)),(n.blockSkip!==k0||o.includes("[")||o.includes("`")||o.includes("<"))&&(o=this.#l(o,t,i)),o=this.options.hooks?.emStrongMask?.call({lexer:this},o)??o,o}#o(t){let e="Infinite loop on byte: "+t;if(this.options.silent)console.error(e);else throw new Error(e)}};as.blockTokens=me.prototype.blockTokens;as.inline=me.prototype.inline;ls=class{options;parser;constructor(t){this.options=t||$i}space(t){return""}code({text:t,lang:e,escaped:i}){let o=(e||"").trim().match(it.notSpaceStart)?.[0],n=t?t.replace(it.endingNewline,"")+`
`:"";return o?'<pre><code class="language-'+pe(o)+'">'+(i?n:pe(n,!0))+`</code></pre>
`:"<pre><code>"+(i?n:pe(n,!0))+`</code></pre>
`}blockquote({tokens:t}){return`<blockquote>
${this.parser.parse(t)}</blockquote>
`}html({text:t}){return t}def(t){return""}heading({tokens:t,depth:e}){return`<h${e}>${this.parser.parseInline(t)}</h${e}>
`}hr(t){return`<hr>
`}list(t){let e=t.ordered,i=t.start,o="";for(let s=0;s<t.items.length;s++){let a=t.items[s];o+=this.listitem(a)}let n=e?"ol":"ul",r=e&&i!==1?' start="'+i+'"':"";return"<"+n+r+`>
`+o+"</"+n+`>
`}listitem(t){return`<li>${this.parser.parse(t.tokens)}</li>
`}checkbox({checked:t}){return"<input "+(t?'checked="" ':"")+'disabled="" type="checkbox"> '}paragraph({tokens:t}){return`<p>${this.parser.parseInline(t)}</p>
`}table(t){let e="",i="";for(let n=0;n<t.header.length;n++)i+=this.tablecell(t.header[n]);e+=this.tablerow({text:i});let o="";for(let n=0;n<t.rows.length;n++){let r=t.rows[n];i="";for(let s=0;s<r.length;s++)i+=this.tablecell(r[s]);o+=this.tablerow({text:i})}return o&&(o=`<tbody>${o}</tbody>`),`<table>
<thead>
`+e+`</thead>
`+o+`</table>
`}tablerow({text:t}){return`<tr>
${t}</tr>
`}tablecell(t){let e=this.parser.parseInline(t.tokens),i=t.header?"th":"td";return(t.align?`<${i} align="${t.align}">`:`<${i}>`)+e+`</${i}>
`}strong({tokens:t}){return`<strong>${this.parser.parseInline(t)}</strong>`}em({tokens:t}){return`<em>${this.parser.parseInline(t)}</em>`}codespan({text:t}){return`<code>${pe(t,!0)}</code>`}br(t){return"<br>"}del({tokens:t}){return`<del>${this.parser.parseInline(t)}</del>`}link({href:t,title:e,text:i,tokens:o,autolink:n}){let r=n?pe(i,!0):this.parser.parseInline(o),s=Jd(t);if(s===null)return r;t=pe(s,n);let a='<a href="'+t+'"';return e&&(a+=' title="'+pe(e)+'"'),a+=">"+r+"</a>",a}image({href:t,title:e,text:i,tokens:o}){o&&(i=this.parser.parseInline(Qa(o),this.parser.textRenderer));let n=Jd(t);if(n===null)return pe(i);t=n;let r=`<img src="${pe(t)}" alt="${pe(i)}"`;return e&&(r+=` title="${pe(e)}"`),r+=">",r}text(t){return"tokens"in t&&t.tokens?this.parser.parseInline(t.tokens):"escaped"in t&&t.escaped?t.text:pe(t.text)}},ml=class{parser;strong({text:t,tokens:e}){return e?this.parser.parseInline(e,this):t}em({text:t,tokens:e}){return e?this.parser.parseInline(e,this):t}codespan({text:t}){return t}del({text:t,tokens:e}){return e?this.parser.parseInline(e,this):t}html({text:t}){return t}text({text:t}){return t}link({text:t,tokens:e}){return e?this.parser.parseInline(e,this):t}image({text:t,tokens:e}){return e?this.parser.parseInline(e,this):t}br(){return`
`}checkbox({raw:t}){return t}},Ya=new WeakSet;Ze=class{options;renderer;textRenderer;constructor(t){this.options=t||$i,this.options.renderer=this.options.renderer||new ls,this.renderer=this.options.renderer,this.renderer.options=this.options,this.renderer.parser=this,this.textRenderer=new ml,this.textRenderer.parser=this}static parse(t,e){return yu(t,!1,e)}static parseInline(t,e){return yu(t,!0,e)}parse(t){this.renderer.parser=this;let e=this.options.extensions?.renderers,i="";for(let o=0;o<t.length;o++){let n=t[o];if(e&&Object.hasOwn(e,n.type)&&e[n.type]){let s=n,a=e[s.type].call({parser:this},s);if(a!==!1||!["space","hr","heading","code","table","blockquote","list","checkbox","html","def","paragraph","text"].includes(s.type)){i+=a===!1?"":a??"";continue}}let r=n;switch(r.type){case"space":{i+=this.renderer.space(r);break}case"hr":{i+=this.renderer.hr(r);break}case"heading":{i+=this.renderer.heading(r);break}case"code":{i+=this.renderer.code(r);break}case"table":{i+=this.renderer.table(r);break}case"blockquote":{i+=this.renderer.blockquote(r);break}case"list":{i+=this.renderer.list(r);break}case"checkbox":{i+=this.renderer.checkbox(r);break}case"html":{i+=this.renderer.html(r);break}case"def":{i+=this.renderer.def(r);break}case"paragraph":{i+=this.renderer.paragraph(r);break}case"text":{i+=this.renderer.text(r);break}default:{let s='Token with "'+r.type+'" type was not found.';if(this.options.silent)return console.error(s),"";throw new Error(s)}}}return i}parseInline(t,e=this.renderer){e.parser=this;let i=this.options.extensions?.renderers,o="";for(let n=0;n<t.length;n++){let r=t[n];if(i&&Object.hasOwn(i,r.type)&&i[r.type]){let a=i[r.type].call({parser:this},r);if(a!==!1||!["escape","html","link","image","checkbox","strong","em","codespan","br","del","text"].includes(r.type)){o+=a===!1?"":a??"";continue}}let s=r;switch(s.type){case"escape":{o+=e.text(s);break}case"html":{o+=e.html(s);break}case"link":{o+=e.link(s);break}case"image":{o+=e.image(s);break}case"checkbox":{o+=e.checkbox(s);break}case"strong":{o+=e.strong(s);break}case"em":{o+=e.em(s);break}case"codespan":{o+=e.codespan(s);break}case"br":{o+=e.br(s);break}case"del":{o+=e.del(s);break}case"text":{o+=e.text(s);break}default:{let a='Token with "'+s.type+'" type was not found.';if(this.options.silent)return console.error(a),"";throw new Error(a)}}}return o}},ko=class{options;block;constructor(t){this.options=t||$i}static passThroughHooks=new Set(["preprocess","postprocess","processAllTokens","emStrongMask"]);static passThroughHooksRespectAsync=new Set(["preprocess","postprocess","processAllTokens"]);preprocess(t){return t}postprocess(t){return t}processAllTokens(t){return t}emStrongMask(t){return t}provideLexer(t=this.block){return t?me.lex:me.lexInline}provideParser(t=this.block){return t?Ze.parse:Ze.parseInline}},L0=new Set(["options","parser"]),A0=new Set(["options","rules","lexer"]),E0=new Set(["options","block"]);_0=class{#t=0;defaults=Ja();options=this.setOptions;parse=this.#e(!0);parseInline=this.#e(!1);Parser=Ze;Renderer=ls;TextRenderer=ml;Lexer=me;Tokenizer=ne;Hooks=ko;constructor(...t){this.use(...t)}walkTokens(t,e){return this.walkTokensWithExtensions(t,e,this.defaults.extensions)}walkTokensWithExtensions(t,e,i){let o=[];for(let n of t)switch(Yi(o,e.call(this,n)),n.type){case"table":{let r=n;for(let s of r.header)Yi(o,this.walkTokensWithExtensions(s.tokens,e,i));for(let s of r.rows)for(let a of s)Yi(o,this.walkTokensWithExtensions(a.tokens,e,i));break}case"list":{let r=n;Yi(o,this.walkTokensWithExtensions(r.items,e,i));break}default:{let r=n,s=i?.childTokens&&Object.hasOwn(i.childTokens,r.type)?i.childTokens[r.type]:void 0;s?s.forEach(a=>{if(r[a]){let l=r[a].flat(1/0);Yi(o,this.walkTokensWithExtensions(l,e,i))}}):r.tokens&&Yi(o,this.walkTokensWithExtensions(r.tokens,e,i))}}return o}use(...t){return t.forEach(e=>{let i={...e};if(i.async=this.defaults.async||i.async||!1,e.extensions){let o=this.defaults.extensions||{renderers:Object.create(null),childTokens:Object.create(null)};e.extensions.forEach(n=>{if(!n.name)throw new Error("extension name required");if("renderer"in n&&n.renderer){let r=n.renderer,s=o.renderers[n.name];s?o.renderers[n.name]=function(...a){let l=r.apply(this,a);return l===!1&&(l=s.apply(this,a)),l}:o.renderers[n.name]=r}if("tokenizer"in n&&n.tokenizer){if(!n.level||n.level!=="block"&&n.level!=="inline")throw new Error("extension level must be 'block' or 'inline'");let r=o[n.level];r?r.unshift(n.tokenizer):o[n.level]=[n.tokenizer],n.start&&(n.level==="block"?o.startBlock?o.startBlock.push(n.start):o.startBlock=[n.start]:n.level==="inline"&&(o.startInline?o.startInline.push(n.start):o.startInline=[n.start]))}"childTokens"in n&&n.childTokens&&(o.childTokens[n.name]=n.childTokens)}),i.extensions=o}else"extensions"in i&&delete i.extensions;if(e.renderer){let o=this.defaults.renderer||new ls(this.defaults);for(let n in e.renderer){if(!(n in o)||n in Object.prototype)throw new Error(`renderer '${n}' does not exist`);if(L0.has(n))continue;let r=n,s=e.renderer[r];if(s===void 0)continue;let a=o[r];o[r]=(...l)=>{let h=s.apply(o,l);return h===!1&&(h=a.apply(o,l)),h===!1?"":h??""}}i.renderer=o}else"renderer"in i&&delete i.renderer;if(e.tokenizer){let o=this.defaults.tokenizer||new ne(this.defaults);for(let n in e.tokenizer){if(!(n in o)||n in Object.prototype)throw new Error(`tokenizer '${n}' does not exist`);if(A0.has(n))continue;let r=n,s=e.tokenizer[r];if(s===void 0)continue;let a=o[r];o[r]=(...l)=>{let h=s.apply(o,l);return h===!1&&(h=a.apply(o,l)),h}}i.tokenizer=o}else"tokenizer"in i&&delete i.tokenizer;if(e.hooks){let o=this.defaults.hooks||new ko;for(let n in e.hooks){if(!(n in o)||n in Object.prototype)throw new Error(`hook '${n}' does not exist`);if(E0.has(n))continue;let r=n,s=e.hooks[r];if(s===void 0)continue;let a=o[r];if(ko.passThroughHooks.has(n)){let l=ko.passThroughHooksRespectAsync.has(n);o[r]=function(h){let d=(this&&typeof this=="object"?"options"in this&&this.options?this:"lexer"in this?this.lexer?.options?.hooks:void 0:void 0)??o;if(l&&d.options.async)return(async()=>{let b=await s.call(d,h);return a.call(d,b)})();let p=s.call(d,h);return a.call(d,p)}}else o[r]=function(...l){let h=this&&typeof this=="object"&&this.options?this:o;if(h.options.async)return(async()=>{let p=await s.apply(h,l);return p===!1&&(p=await a.apply(h,l)),p})();let d=s.apply(h,l);return d===!1&&(d=a.apply(h,l)),d}}i.hooks=o}else"hooks"in i&&delete i.hooks;if(e.walkTokens){let o=this.defaults.walkTokens,n=e.walkTokens;i.walkTokens=function(r){let s=[];return Yi(s,n.call(this,r)),o&&Yi(s,o.call(this,r)),s}}else"walkTokens"in i&&delete i.walkTokens;this.defaults={...this.defaults,...i}}),this}setOptions(t){return this.defaults={...this.defaults,...t},this}lexer(t,e){return me.lex(t,e??this.defaults)}parser(t,e){return Ze.parse(t,e??this.defaults)}#e(t){return(e,i)=>{let o={...i},n={...this.defaults,...o},r=this.#i(!!n.silent,!!n.async);if(this.defaults.async===!0&&o.async===!1)return r(new Error("marked(): The async option was set to true by an extension. Remove async: false from the parse options object to return a Promise."));if(typeof e>"u"||e===null)return r(new Error("marked(): input parameter is undefined or null"));if(typeof e!="string")return r(new Error("marked(): input parameter is of type "+Object.prototype.toString.call(e)+", string expected"));if(n.hooks&&((n.async||this.#t||n.hooks!==this.defaults.hooks)&&Object.getPrototypeOf(n.hooks)===ko.prototype&&(n.hooks=Object.assign(Object.create(ko.prototype),n.hooks)),n.hooks.options=n,n.hooks.block=t),n.async)return(async()=>{let a=n.hooks?await n.hooks.preprocess(e):e,l=await(n.hooks?await n.hooks.provideLexer(t):t?me.lex:me.lexInline)(a,n),h=n.hooks?await n.hooks.processAllTokens(l):l;n.walkTokens&&await Promise.all(this.walkTokensWithExtensions(h,n.walkTokens,n.extensions));let d=await(n.hooks?await n.hooks.provideParser(t):t?Ze.parse:Ze.parseInline)(h,n);return n.hooks?await n.hooks.postprocess(d):d})().catch(r);let s=n.hooks;try{s&&(this.#t++,e=s.preprocess(e));let a=(n.hooks?n.hooks.provideLexer(t):t?me.lex:me.lexInline)(e,n);n.hooks&&(a=n.hooks.processAllTokens(a)),n.walkTokens&&this.walkTokensWithExtensions(a,n.walkTokens,n.extensions);let l=(n.hooks?n.hooks.provideParser(t):t?Ze.parse:Ze.parseInline)(a,n);return n.hooks&&(l=n.hooks.postprocess(l)),l}catch(a){return r(a)}finally{s&&this.#t--}}}#i(t,e){return i=>{let o=i instanceof Error?i:new Error(String(i)),n=o.message+`
Please report this to https://github.com/markedjs/marked.`;if(t){let r="<p>An error occurred:</p><pre>"+pe(n,!0)+"</pre>";return e?Promise.resolve(r):r}try{o.message=n}catch{}if(e)return Promise.reject(o);throw o}}},So=new _0;gt.options=gt.setOptions=function(t){return So.setOptions(t),gt.defaults=So.defaults,xu(gt.defaults),gt};gt.getDefaults=Ja;gt.defaults=$i;gt.use=z0;gt.walkTokens=function(t,e){return So.walkTokens(t,e)};gt.parseInline=T0;gt.Parser=Ze;gt.parser=Ze.parse;gt.Renderer=ls;gt.TextRenderer=ml;gt.Lexer=me;gt.lexer=me.lex;gt.Tokenizer=ne;gt.Hooks=ko;gt.parse=gt;aC=gt.options,lC=gt.setOptions,cC=gt.walkTokens,hC=gt.parseInline,dC=Ze.parse,uC=me.lex});var $0=Tp(()=>{Jc();Fh();Bh();Gh();Qh();td();dd();bd();kd();Cd();Ed();_d();Kd();Qu();Qs("default",{resolver:()=>'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"/%3E'});gt.use({gfm:!0,breaks:!0});window.StudioUI={markdown(t){return Xd.sanitize(gt.parse(String(t??"")),{ALLOWED_TAGS:["p","br","strong","em","del","code","pre","ul","ol","li","h1","h2","h3","h4","h5","h6","blockquote","hr","table","thead","tbody","tr","th","td"],ALLOWED_ATTR:["start"]})}}});$0();})();
