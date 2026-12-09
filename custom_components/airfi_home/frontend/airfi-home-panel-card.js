var M=globalThis,j=M.ShadowRoot&&(M.ShadyCSS===void 0||M.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,F=Symbol(),ct=new WeakMap,x=class{constructor(t,e,s){if(this._$cssResult$=!0,s!==F)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o,e=this.t;if(j&&t===void 0){let s=e!==void 0&&e.length===1;s&&(t=ct.get(e)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),s&&ct.set(e,t))}return t}toString(){return this.cssText}},dt=n=>new x(typeof n=="string"?n:n+"",void 0,F),V=(n,...t)=>{let e=n.length===1?n[0]:t.reduce((s,i,o)=>s+(r=>{if(r._$cssResult$===!0)return r.cssText;if(typeof r=="number")return r;throw Error("Value passed to 'css' function must be a 'css' function result: "+r+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+n[o+1],n[0]);return new x(e,n,F)},ht=(n,t)=>{if(j)n.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let e of t){let s=document.createElement("style"),i=M.litNonce;i!==void 0&&s.setAttribute("nonce",i),s.textContent=e.cssText,n.appendChild(s)}},K=j?n=>n:n=>n instanceof CSSStyleSheet?(t=>{let e="";for(let s of t.cssRules)e+=s.cssText;return dt(e)})(n):n;var{is:jt,defineProperty:Lt,getOwnPropertyDescriptor:Dt,getOwnPropertyNames:Ut,getOwnPropertySymbols:It,getPrototypeOf:Bt}=Object,L=globalThis,pt=L.trustedTypes,Ft=pt?pt.emptyScript:"",Vt=L.reactiveElementPolyfillSupport,C=(n,t)=>n,Y={toAttribute(n,t){switch(t){case Boolean:n=n?Ft:null;break;case Object:case Array:n=n==null?n:JSON.stringify(n)}return n},fromAttribute(n,t){let e=n;switch(t){case Boolean:e=n!==null;break;case Number:e=n===null?null:Number(n);break;case Object:case Array:try{e=JSON.parse(n)}catch{e=null}}return e}},mt=(n,t)=>!jt(n,t),ut={attribute:!0,type:String,converter:Y,reflect:!1,useDefault:!1,hasChanged:mt};Symbol.metadata??=Symbol("metadata"),L.litPropertyMetadata??=new WeakMap;var _=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=ut){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){let s=Symbol(),i=this.getPropertyDescriptor(t,s,e);i!==void 0&&Lt(this.prototype,t,i)}}static getPropertyDescriptor(t,e,s){let{get:i,set:o}=Dt(this.prototype,t)??{get(){return this[e]},set(r){this[e]=r}};return{get:i,set(r){let c=i?.call(this);o?.call(this,r),this.requestUpdate(t,c,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??ut}static _$Ei(){if(this.hasOwnProperty(C("elementProperties")))return;let t=Bt(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(C("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(C("properties"))){let e=this.properties,s=[...Ut(e),...It(e)];for(let i of s)this.createProperty(i,e[i])}let t=this[Symbol.metadata];if(t!==null){let e=litPropertyMetadata.get(t);if(e!==void 0)for(let[s,i]of e)this.elementProperties.set(s,i)}this._$Eh=new Map;for(let[e,s]of this.elementProperties){let i=this._$Eu(e,s);i!==void 0&&this._$Eh.set(i,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let e=[];if(Array.isArray(t)){let s=new Set(t.flat(1/0).reverse());for(let i of s)e.unshift(K(i))}else t!==void 0&&e.push(K(t));return e}static _$Eu(t,e){let s=e.attribute;return s===!1?void 0:typeof s=="string"?s:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,e=this.constructor.elementProperties;for(let s of e.keys())this.hasOwnProperty(s)&&(t.set(s,this[s]),delete this[s]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return ht(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,s){this._$AK(t,s)}_$ET(t,e){let s=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,s);if(i!==void 0&&s.reflect===!0){let o=(s.converter?.toAttribute!==void 0?s.converter:Y).toAttribute(e,s.type);this._$Em=t,o==null?this.removeAttribute(i):this.setAttribute(i,o),this._$Em=null}}_$AK(t,e){let s=this.constructor,i=s._$Eh.get(t);if(i!==void 0&&this._$Em!==i){let o=s.getPropertyOptions(i),r=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:Y;this._$Em=i;let c=r.fromAttribute(e,o.type);this[i]=c??this._$Ej?.get(i)??c,this._$Em=null}}requestUpdate(t,e,s,i=!1,o){if(t!==void 0){let r=this.constructor;if(i===!1&&(o=this[t]),s??=r.getPropertyOptions(t),!((s.hasChanged??mt)(o,e)||s.useDefault&&s.reflect&&o===this._$Ej?.get(t)&&!this.hasAttribute(r._$Eu(t,s))))return;this.C(t,e,s)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,e,{useDefault:s,reflect:i,wrapped:o},r){s&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,r??e??this[t]),o!==!0||r!==void 0)||(this._$AL.has(t)||(this.hasUpdated||s||(e=void 0),this._$AL.set(t,e)),i===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,o]of this._$Ep)this[i]=o;this._$Ep=void 0}let s=this.constructor.elementProperties;if(s.size>0)for(let[i,o]of s){let{wrapped:r}=o,c=this[i];r!==!0||this._$AL.has(i)||c===void 0||this.C(i,void 0,o,c)}}let t=!1,e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(s=>s.hostUpdate?.()),this.update(e)):this._$EM()}catch(s){throw t=!1,this._$EM(),s}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(t){}firstUpdated(t){}};_.elementStyles=[],_.shadowRootOptions={mode:"open"},_[C("elementProperties")]=new Map,_[C("finalized")]=new Map,Vt?.({ReactiveElement:_}),(L.reactiveElementVersions??=[]).push("2.1.2");var X=globalThis,ft=n=>n,D=X.trustedTypes,gt=D?D.createPolicy("lit-html",{createHTML:n=>n}):void 0,At="$lit$",v=`lit$${Math.random().toFixed(9).slice(2)}$`,wt="?"+v,Kt=`<${wt}>`,A=document,T=()=>A.createComment(""),O=n=>n===null||typeof n!="object"&&typeof n!="function",tt=Array.isArray,Yt=n=>tt(n)||typeof n?.[Symbol.iterator]=="function",W=`[ 	
\f\r]`,N=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,_t=/-->/g,yt=/>/g,b=RegExp(`>|${W}(?:([^\\s"'>=/]+)(${W}*=${W}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),vt=/'/g,bt=/"/g,Et=/^(?:script|style|textarea|title)$/i,et=n=>(t,...e)=>({_$litType$:n,strings:t,values:e}),m=et(1),he=et(2),pe=et(3),w=Symbol.for("lit-noChange"),d=Symbol.for("lit-nothing"),$t=new WeakMap,$=A.createTreeWalker(A,129);function St(n,t){if(!tt(n)||!n.hasOwnProperty("raw"))throw Error("invalid template strings array");return gt!==void 0?gt.createHTML(t):t}var Wt=(n,t)=>{let e=n.length-1,s=[],i,o=t===2?"<svg>":t===3?"<math>":"",r=N;for(let c=0;c<e;c++){let a=n[c],l,p,h=-1,u=0;for(;u<a.length&&(r.lastIndex=u,p=r.exec(a),p!==null);)u=r.lastIndex,r===N?p[1]==="!--"?r=_t:p[1]!==void 0?r=yt:p[2]!==void 0?(Et.test(p[2])&&(i=RegExp("</"+p[2],"g")),r=b):p[3]!==void 0&&(r=b):r===b?p[0]===">"?(r=i??N,h=-1):p[1]===void 0?h=-2:(h=r.lastIndex-p[2].length,l=p[1],r=p[3]===void 0?b:p[3]==='"'?bt:vt):r===bt||r===vt?r=b:r===_t||r===yt?r=N:(r=b,i=void 0);let f=r===b&&n[c+1].startsWith("/>")?" ":"";o+=r===N?a+Kt:h>=0?(s.push(l),a.slice(0,h)+At+a.slice(h)+v+f):a+v+(h===-2?c:f)}return[St(n,o+(n[e]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),s]},P=class n{constructor({strings:t,_$litType$:e},s){let i;this.parts=[];let o=0,r=0,c=t.length-1,a=this.parts,[l,p]=Wt(t,e);if(this.el=n.createElement(l,s),$.currentNode=this.el.content,e===2||e===3){let h=this.el.content.firstChild;h.replaceWith(...h.childNodes)}for(;(i=$.nextNode())!==null&&a.length<c;){if(i.nodeType===1){if(i.hasAttributes())for(let h of i.getAttributeNames())if(h.endsWith(At)){let u=p[r++],f=i.getAttribute(h).split(v),H=/([.?@])?(.*)/.exec(u);a.push({type:1,index:o,name:H[2],strings:f,ctor:H[1]==="."?G:H[1]==="?"?J:H[1]==="@"?Z:S}),i.removeAttribute(h)}else h.startsWith(v)&&(a.push({type:6,index:o}),i.removeAttribute(h));if(Et.test(i.tagName)){let h=i.textContent.split(v),u=h.length-1;if(u>0){i.textContent=D?D.emptyScript:"";for(let f=0;f<u;f++)i.append(h[f],T()),$.nextNode(),a.push({type:2,index:++o});i.append(h[u],T())}}}else if(i.nodeType===8)if(i.data===wt)a.push({type:2,index:o});else{let h=-1;for(;(h=i.data.indexOf(v,h+1))!==-1;)a.push({type:7,index:o}),h+=v.length-1}o++}}static createElement(t,e){let s=A.createElement("template");return s.innerHTML=t,s}};function E(n,t,e=n,s){if(t===w)return t;let i=s!==void 0?e._$Co?.[s]:e._$Cl,o=O(t)?void 0:t._$litDirective$;return i?.constructor!==o&&(i?._$AO?.(!1),o===void 0?i=void 0:(i=new o(n),i._$AT(n,e,s)),s!==void 0?(e._$Co??=[])[s]=i:e._$Cl=i),i!==void 0&&(t=E(n,i._$AS(n,t.values),i,s)),t}var q=class{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:e},parts:s}=this._$AD,i=(t?.creationScope??A).importNode(e,!0);$.currentNode=i;let o=$.nextNode(),r=0,c=0,a=s[0];for(;a!==void 0;){if(r===a.index){let l;a.type===2?l=new R(o,o.nextSibling,this,t):a.type===1?l=new a.ctor(o,a.name,a.strings,this,t):a.type===6&&(l=new Q(o,this,t)),this._$AV.push(l),a=s[++c]}r!==a?.index&&(o=$.nextNode(),r++)}return $.currentNode=A,i}p(t){let e=0;for(let s of this._$AV)s!==void 0&&(s.strings!==void 0?(s._$AI(t,s,e),e+=s.strings.length-2):s._$AI(t[e])),e++}},R=class n{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,s,i){this.type=2,this._$AH=d,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=s,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,e=this._$AM;return e!==void 0&&t?.nodeType===11&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=E(this,t,e),O(t)?t===d||t==null||t===""?(this._$AH!==d&&this._$AR(),this._$AH=d):t!==this._$AH&&t!==w&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):Yt(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==d&&O(this._$AH)?this._$AA.nextSibling.data=t:this.T(A.createTextNode(t)),this._$AH=t}$(t){let{values:e,_$litType$:s}=t,i=typeof s=="number"?this._$AC(t):(s.el===void 0&&(s.el=P.createElement(St(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===i)this._$AH.p(e);else{let o=new q(i,this),r=o.u(this.options);o.p(e),this.T(r),this._$AH=o}}_$AC(t){let e=$t.get(t.strings);return e===void 0&&$t.set(t.strings,e=new P(t)),e}k(t){tt(this._$AH)||(this._$AH=[],this._$AR());let e=this._$AH,s,i=0;for(let o of t)i===e.length?e.push(s=new n(this.O(T()),this.O(T()),this,this.options)):s=e[i],s._$AI(o),i++;i<e.length&&(this._$AR(s&&s._$AB.nextSibling,i),e.length=i)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){let s=ft(t).nextSibling;ft(t).remove(),t=s}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},S=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,s,i,o){this.type=1,this._$AH=d,this._$AN=void 0,this.element=t,this.name=e,this._$AM=i,this.options=o,s.length>2||s[0]!==""||s[1]!==""?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=d}_$AI(t,e=this,s,i){let o=this.strings,r=!1;if(o===void 0)t=E(this,t,e,0),r=!O(t)||t!==this._$AH&&t!==w,r&&(this._$AH=t);else{let c=t,a,l;for(t=o[0],a=0;a<o.length-1;a++)l=E(this,c[s+a],e,a),l===w&&(l=this._$AH[a]),r||=!O(l)||l!==this._$AH[a],l===d?t=d:t!==d&&(t+=(l??"")+o[a+1]),this._$AH[a]=l}r&&!i&&this.j(t)}j(t){t===d?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},G=class extends S{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===d?void 0:t}},J=class extends S{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==d)}},Z=class extends S{constructor(t,e,s,i,o){super(t,e,s,i,o),this.type=5}_$AI(t,e=this){if((t=E(this,t,e,0)??d)===w)return;let s=this._$AH,i=t===d&&s!==d||t.capture!==s.capture||t.once!==s.once||t.passive!==s.passive,o=t!==d&&(s===d||i);i&&this.element.removeEventListener(this.name,this,s),o&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},Q=class{constructor(t,e,s){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(t){E(this,t)}};var qt=X.litHtmlPolyfillSupport;qt?.(P,R),(X.litHtmlVersions??=[]).push("3.3.3");var kt=(n,t,e)=>{let s=e?.renderBefore??t,i=s._$litPart$;if(i===void 0){let o=e?.renderBefore??null;s._$litPart$=i=new R(t.insertBefore(T(),o),o,void 0,e??{})}return i._$AI(n),i};var st=globalThis,g=class extends _{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=kt(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return w}};g._$litElement$=!0,g.finalized=!0,st.litElementHydrateSupport?.({LitElement:g});var Gt=st.litElementPolyfillSupport;Gt?.({LitElement:g});(st.litElementVersions??=[]).push("4.2.2");var y="airfi_home",k="airfi-home-panel-card",xt=["switch","sensor"],Ct=["sensor","number"],Nt=["top","bottom"],U={type:"entity"};function I(n){return(Array.isArray(n)?n:n===void 0?[]:[n]).flatMap(e=>{if(typeof e=="string")return[{entity:e}];let s=e;return typeof s?.entity=="string"?[s]:[]})}var Tt={faster:"Speed up",slower:"Slow down",fireplace:"Fireplace",sauna:"Sauna",away:"Away",boost:"Boost",speedGroup:"Speed",cardDescription:"Control the ventilation as on the device's own panel",speed:n=>`Speed ${n}`,boostLeft:n=>`Boost ${n} min`,boostMinutes:n=>`Boost for ${n} minutes`,noBoost:"This device does not support boost",noDevice:"Choose an Airfi device in the card settings",editor:{device:"Airfi device",name:"Name in the middle",nameHelper:"Leave empty to show the device's name.",top:"Upper middle slot",top_name:"Upper slot name",bottom:"Lower middle slot",bottom_name:"Lower slot name",slotHelper:"Lists the chosen unit's switches and sensors that are enabled: a switch turns on and off, a sensor shows its value. Fireplace function, Sauna function and Boosted cooling are disabled until you enable them on the device's page.",labels:"Button names",show_name:"Show the name",show_status:"Show the status",readouts:"States in the middle",readoutEntity:"Entity",readoutName:"Name"}},Jt={faster:"Lis\xE4\xE4",slower:"V\xE4henn\xE4",fasterSpoken:"Lis\xE4\xE4 nopeutta",slowerSpoken:"V\xE4henn\xE4 nopeutta",fireplace:"Takka",sauna:"Sauna",away:"Poissa",boost:"Tehostus",speedGroup:"Nopeus",cardDescription:"Ohjaa ilmanvaihtoa kuten laitteen omalla ohjauspaneelilla",speed:n=>`Nopeus ${n}`,boostLeft:n=>`Tehostus ${n} min`,boostMinutes:n=>`Tehostus ${n} minuutiksi`,noBoost:"T\xE4m\xE4 laite ei tue tehostusta",noDevice:"Valitse Airfi-laite kortin asetuksista",editor:{device:"Airfi-laite",name:"Keskell\xE4 n\xE4kyv\xE4 nimi",nameHelper:"J\xE4t\xE4 tyhj\xE4ksi, niin kortti n\xE4ytt\xE4\xE4 laitteen nimen.",top:"Ylempi keskipaikka",top_name:"Ylemm\xE4n keskipaikan nimi",bottom:"Alempi keskipaikka",bottom_name:"Alemman keskipaikan nimi",slotHelper:"Listassa ovat valitun laitteen k\xE4yt\xF6ss\xE4 olevat kytkimet ja anturit: kytkin kytket\xE4\xE4n p\xE4\xE4lle ja pois, anturista n\xE4ytet\xE4\xE4n arvo. Takkatoiminto, Saunatoiminto ja Tehostettu viilennys ovat poissa k\xE4yt\xF6st\xE4, kunnes otat ne k\xE4ytt\xF6\xF6n laitteen sivulla.",labels:"Painikkeiden nimet",show_name:"N\xE4yt\xE4 nimi",show_status:"N\xE4yt\xE4 tila",readouts:"Keskell\xE4 n\xE4ytett\xE4v\xE4t tilat",readoutEntity:"Entiteetti",readoutName:"Nimi"}},Zt={faster:"\xD6ka hastigheten",slower:"S\xE4nk hastigheten",fireplace:"Eldstad",sauna:"Bastu",away:"Borta",boost:"Forcering",speedGroup:"Hastighet",cardDescription:"Styr ventilationen som fr\xE5n enhetens egen panel",speed:n=>`Hastighet ${n}`,boostLeft:n=>`Forcering ${n} min`,boostMinutes:n=>`Forcering i ${n} minuter`,noBoost:"Den h\xE4r enheten st\xF6der inte forcering",noDevice:"V\xE4lj en Airfi-enhet i kortets inst\xE4llningar",editor:{device:"Airfi-enhet",name:"Namn i mitten",nameHelper:"L\xE4mna tomt f\xF6r att visa enhetens namn.",top:"\xD6vre mittplats",top_name:"Namn i \xF6vre mittplatsen",bottom:"Nedre mittplats",bottom_name:"Namn i nedre mittplatsen",slotHelper:"Listan visar den valda enhetens brytare och sensorer som \xE4r aktiverade: en brytare sl\xE5s p\xE5 och av, en sensor visar sitt v\xE4rde. Brast\xE4ndningsfunktion, Bastufunktion och F\xF6rb\xE4ttrad kylning \xE4r inaktiverade tills du aktiverar dem p\xE5 enhetens sida.",labels:"Knappnamn",show_name:"Visa namnet",show_status:"Visa statusen",readouts:"Tillst\xE5nd i mitten",readoutEntity:"Entitet",readoutName:"Namn"}},Qt={faster:"Zwi\u0119ksz pr\u0119dko\u015B\u0107",slower:"Zmniejsz pr\u0119dko\u015B\u0107",fireplace:"Kominek",sauna:"Sauna",away:"Poza domem",boost:"Intensywna wentylacja",speedGroup:"Pr\u0119dko\u015B\u0107",cardDescription:"Steruj wentylacj\u0105 jak z panelu urz\u0105dzenia",speed:n=>`Pr\u0119dko\u015B\u0107 ${n}`,boostLeft:n=>`Intensywna wentylacja ${n} min`,boostMinutes:n=>`Intensywna wentylacja przez ${n} minut`,noBoost:"To urz\u0105dzenie nie obs\u0142uguje intensywnej wentylacji",noDevice:"Wybierz urz\u0105dzenie Airfi w ustawieniach karty",editor:{device:"Urz\u0105dzenie Airfi",name:"Nazwa na \u015Brodku",nameHelper:"Pozostaw puste, aby pokaza\u0107 nazw\u0119 urz\u0105dzenia.",top:"G\xF3rne miejsce \u015Brodkowe",top_name:"Nazwa g\xF3rnego miejsca",bottom:"Dolne miejsce \u015Brodkowe",bottom_name:"Nazwa dolnego miejsca",slotHelper:"Lista zawiera w\u0142\u0105czone prze\u0142\u0105czniki i czujniki wybranego urz\u0105dzenia: prze\u0142\u0105cznik w\u0142\u0105cza i wy\u0142\u0105cza, czujnik pokazuje swoj\u0105 warto\u015B\u0107. Funkcja kominka, Funkcja sauny i Wzmocnione ch\u0142odzenie s\u0105 wy\u0142\u0105czone, dop\xF3ki nie w\u0142\u0105czysz ich na stronie urz\u0105dzenia.",labels:"Nazwy przycisk\xF3w",show_name:"Poka\u017C nazw\u0119",show_status:"Poka\u017C stan",readouts:"Stany na \u015Brodku",readoutEntity:"Encja",readoutName:"Nazwa"}},Xt={en:Tt,fi:Jt,sv:Zt,pl:Qt};function z(n){let t=(n??"en").split("-")[0];return Xt[t]??Tt}var rt=`${k}-editor`,it={entity_name:{default_name:U}};function nt(n){return n.split(".")[0]}function te(n,t,e){return Object.values(n.entities).flatMap(s=>s?.device_id===t&&s.platform===y&&e.includes(nt(s.entity_id))?[s.entity_id]:[])}function Ot(n,t,e){return{entity:{filter:{integration:y,domain:e},...t?{include_entities:te(n,t,e)}:{}}}}function ee(n,t,e){let s=Ot(n,t,xt);return[{name:"device",required:!0,selector:{device:{filter:{integration:y}}}},{name:"name",selector:{text:{}}},{name:"top",selector:s},{name:"top_name",selector:it,context:{entity:"top"}},{name:"bottom",selector:s},{name:"bottom_name",selector:it,context:{entity:"bottom"}},{name:"labels",selector:{boolean:{}}},{name:"show_name",default:!0,selector:{boolean:{}}},{name:"show_status",default:!0,selector:{boolean:{}}},{name:"readouts",selector:{object:{multiple:!0,label_field:"entity",fields:{entity:{label:e.editor.readoutEntity,required:!0,selector:Ot(n,t,Ct)},name:{label:e.editor.readoutName,selector:it}}}}}]}function Pt(n,t,e){let s=n.entities[t];if(s?.platform!==y||!s.translation_key)return;if(s.device_id===e)return t;let i=nt(t);return Object.values(n.entities).find(o=>o?.device_id===e&&o.platform===y&&o.translation_key===s.translation_key&&nt(o.entity_id)===i)?.entity_id}function se(n,t,e){let s={...t,device:e};for(let i of Nt){let o=t[i];if(!o)continue;let r=Pt(n,o,e);r?s[i]=r:(delete s[i],delete s[`${i}_name`])}return t.readouts!==void 0&&(s.readouts=I(t.readouts).flatMap(i=>{let o=Pt(n,i.entity,e);return o?[{...i,entity:o}]:[]})),s}async function Rt(){if(!customElements.get("ha-form"))for(let n of["hui-tile-card","hui-button-card"]){let t=customElements.get(n);if(t?.getConfigElement){await t.getConfigElement();return}}}var ot=class extends g{static{this.properties={hass:{attribute:!1},_config:{state:!0}}}setConfig(t){this._config=t}render(){if(!this.hass||!this._config)return d;let t=z(this.hass.language),e={top:t.editor.slotHelper,name:t.editor.nameHelper};return m`<ha-form
      .hass=${this.hass}
      .data=${this._config}
      .schema=${ee(this.hass,this._config.device,t)}
      .computeLabel=${s=>t.editor[s.name]??s.name}
      .computeHelper=${s=>e[s.name]}
      @value-changed=${this._valueChanged}
    ></ha-form>`}_valueChanged(t){t.stopPropagation();let e=t.detail.value;this.hass&&e.device&&e.device!==this._config?.device&&(e=se(this.hass,e,e.device)),this._config=e,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:e},bubbles:!0,composed:!0}))}};customElements.define(rt,ot);var at={fan:["fan","fan"],fireplace:["switch","fireplace_function"],sauna:["switch","sauna_function"],boost:["select","boost_timer"],boostEnd:["sensor","boost_end"]};var zt=V`
  :host {
    display: block;
    height: 100%;
  }
  ha-card {
    height: 100%;
  }
  ha-icon,
  ha-state-icon {
    --mdc-icon-size: 26px;
  }

  .card {
    color: var(--primary-text-color);
    --c-tile: var(--secondary-background-color, rgba(127, 127, 127, 0.1));
    --c-primary: var(--primary-color);
    --c-primary-soft: rgba(var(--rgb-primary-color, 3, 169, 244), 0.15);
    --key-max-width: 176px;
    box-sizing: border-box;
    height: 100%;
    padding: 14px 12px;
  }
  .panel {
    display: grid;
    height: 100%;
    grid-template-columns: repeat(3, 1fr);
    grid-template-rows: minmax(min-content, 1fr) minmax(min-content, 3fr) minmax(min-content, 1fr);
    column-gap: 8px;
    row-gap: 10px;
    justify-items: center;
    align-items: center;
  }
  .panel.no-middle {
    grid-template-columns: repeat(2, 1fr);
  }
  .cell {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    width: 100%;
    align-self: stretch;
  }
  .cell .key {
    flex: 1;
  }
  .key {
    font: inherit;
    border: 0;
    cursor: pointer;
    color: inherit;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    width: 100%;
    max-width: var(--key-max-width);
    min-height: 56px;
    padding: 8px 4px;
    border-radius: 12px;
    background: var(--c-tile);
    -webkit-tap-highlight-color: transparent;
  }
  .key .main {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .key .value {
    font-size: 0.85rem;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
  }
  .key .label {
    font-size: 0.74rem;
  }
  .key:disabled {
    cursor: not-allowed;
    opacity: 0.35;
  }
  .key:focus-visible,
  .vseg button:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: 2px;
  }
  .center {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    text-align: center;
  }
  .name {
    font-size: 1.05rem;
    font-weight: 500;
    letter-spacing: 0.02em;
  }
  .status {
    font-size: 0.78rem;
    line-height: 1.35;
  }
  .readouts {
    display: grid;
    grid-template-columns: auto auto;
    gap: 1px 8px;
    font-size: 0.74rem;
    margin: 4px 0 0;
    font-variant-numeric: tabular-nums;
  }
  .readouts dt {
    text-align: right;
  }
  .readouts dd {
    margin: 0;
    text-align: left;
    font-weight: 500;
  }
  .column {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-self: stretch;
    width: 100%;
  }
  .dim {
    opacity: 0.35;
  }
  .note {
    grid-column: 1 / -1;
    font-size: 0.74rem;
    text-align: center;
  }

  .key.on {
    color: var(--c-primary);
    background: color-mix(in srgb, currentColor 15%, transparent);
  }
  .key.on.switch {
    color: var(--state-switch-on-color, var(--state-switch-active-color, var(--amber-color, #ffc107)));
  }
  .key.on.switch .label {
    color: var(--primary-text-color);
  }
  .status,
  .readouts dt,
  .note {
    color: var(--secondary-text-color);
  }
  .vseg {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 4px;
    border-radius: 14px;
    background: var(--c-primary-soft);
    width: 100%;
    max-width: var(--key-max-width);
    height: 100%;
    margin: 0 auto;
    box-sizing: border-box;
  }
  .vseg button {
    font: inherit;
    font-size: 1rem;
    font-weight: 500;
    min-height: 28px;
    flex: 1;
    border: 0;
    border-radius: 10px;
    background: transparent;
    color: var(--primary-text-color);
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    font-variant-numeric: tabular-nums;
  }
  .vseg button small {
    font-size: 0.7rem;
    font-weight: 400;
    margin-left: 2px;
    opacity: 0.8;
  }
  .vseg button:hover:not(.selected):not(:disabled) {
    background: var(--c-primary-soft);
  }
  .vseg button.selected {
    background: var(--c-primary);
    color: var(--text-primary-color, #fff);
  }
  .vseg button:disabled {
    cursor: not-allowed;
  }

  @media (prefers-reduced-motion: no-preference) {
    .key,
    .vseg button {
      transition:
        background-color 0.15s,
        transform 0.08s;
    }
    .key:active:not(:disabled) {
      transform: scale(0.96);
    }
  }
`;var B="0",ne=5,oe=[B,"30","60","90","120"],re=new Map(Object.entries(at).map(([n,[t,e]])=>[`${t}.${e}`,n]));function Ht(n,t,e){return e&&n.formatEntityName(t,e)||n.formatEntityName(t,U)}function Mt(n,t){let e={};if(!t)return e;for(let s of Object.values(n.entities)){if(s?.device_id!==t||s.platform!==y)continue;let i=re.get(`${s.entity_id.split(".")[0]}.${s.translation_key}`);i&&(e[i]=s.entity_id)}return e}var lt=class extends g{constructor(){super(...arguments);this._roleIds={}}static{this.styles=zt}static{this.properties={hass:{attribute:!1},_config:{state:!0}}}static async getConfigElement(){return await Rt(),document.createElement(rt)}static getStubConfig(e){let s=Object.values(e.entities).find(a=>a?.platform===y&&a.device_id)?.device_id,i=Mt(e,s),o=a=>{let l=i[a];return l&&e.states[l]?l:void 0},r=o("fireplace"),c=o("sauna");return{type:`custom:${k}`,device:s,...r?{top:r}:{},...c?{bottom:c}:{}}}setConfig(e){this._config={...e,readouts:I(e.readouts)}}getCardSize(){return 6}getGridOptions(){return{columns:12,min_columns:this._hasMiddle?12:6,rows:6,min_rows:5}}shouldUpdate(e){let s=e.get("hass"),i=this.hass;return e.size!==1||!s||!i||s.entities!==i.entities||s.devices!==i.devices||s.language!==i.language||s.locale!==i.locale||s.formatEntityState!==i.formatEntityState||s.formatEntityName!==i.formatEntityName?!0:[...Object.values(this._ids),this._config?.top,this._config?.bottom,...(this._config?.readouts??[]).map(r=>r.entity)].some(r=>r!==void 0&&s.states[r]!==i.states[r])}connectedCallback(){super.connectedCallback(),this._syncTicker()}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this._ticker),this._ticker=void 0}updated(){this._syncTicker()}_syncTicker(){let e=this._boostEndsAt()!==null;e&&this._ticker===void 0?this._ticker=window.setInterval(()=>this.requestUpdate(),3e4):!e&&this._ticker!==void 0&&(window.clearInterval(this._ticker),this._ticker=void 0)}get _t(){return z(this.hass?.language)}get _ids(){let e=this.hass;if(!e)return{};let s=this._config?.device;return(this._roleIdsFrom?.entities!==e.entities||this._roleIdsFrom.device!==s)&&(this._roleIds=Mt(e,s),this._roleIdsFrom={entities:e.entities,device:s}),this._roleIds}_available(e){let s=e?this.hass?.states[e]:void 0;return s&&s.state!=="unavailable"?s:void 0}_state(e){return this._available(this._ids[e])}_isOn(e){return this._state(e)?.state==="on"}get _away(){return this._state("fan")?.state==="off"}get _speedCount(){let e=Number(this._state("fan")?.attributes.percentage_step);return e?Math.round(100/e):ne}get _speed(){let e=this._state("fan"),s=Number(e?.attributes.percentage),i=Number(e?.attributes.percentage_step);return e?.state!=="on"||!s||!i?null:Math.max(1,Math.round(s/i))}get _boostOptions(){let e=this._ids.boost,s=e?this.hass?.states[e]?.attributes.options:void 0;return Array.isArray(s)?s.map(String):oe}get _boostOption(){return this._state("boost")?.state??B}_boostEndsAt(){let e=this._state("boostEnd"),s=e?Date.parse(e.state):NaN;return Number.isNaN(s)?null:s}get _boostLeft(){let e=this._boostEndsAt();return e!==null?Math.max(0,Math.ceil((e-Date.now())/6e4)):Number(this._boostOption)||0}_call(e,s,i={}){let o=this._ids[s];!this.hass||!o||this.hass.callService(at[s][0],e,{entity_id:o,...i})}_setSpeed(e){this._call("set_percentage","fan",{percentage:Math.round(e*100/this._speedCount)})}_step(e){let s=this._speed;s===null?this._call("turn_on","fan"):this._setSpeed(Math.min(this._speedCount,Math.max(1,s+e)))}_setBoost(e){this._call("select_option","boost",{option:e})}_cycleBoost(){let e=this._boostOptions,s=Math.max(0,e.indexOf(this._boostOption));this._setBoost(e[(s+1)%e.length])}_statusText(){let e=this._t,s=this._speed,i=[this._away?e.away:s!==null?e.speed(s):""];this._isOn("fireplace")&&i.push(e.fireplace),this._isOn("sauna")&&i.push(e.sauna);let o=this._boostLeft;return o>0&&i.push(e.boostLeft(o)),i.filter(Boolean).join(" \xB7 ")}_key(e,s,i,o={}){return m`<button
      type="button"
      class="key ${o.cls??""} ${o.on?"on":""}"
      aria-label=${o.value===void 0?o.spoken??i:`${i}: ${o.value}`}
      aria-pressed=${o.pressed===void 0?d:String(o.pressed)}
      ?disabled=${o.disabled??!1}
      @click=${e}
    >
      <span class="main">
        ${typeof s=="string"?m`<ha-icon .icon=${s}></ha-icon>`:s}
        ${o.value===void 0?d:m`<span class="value">${o.value}</span>`}
      </span>
      ${this._config?.labels?m`<span class="label">${i}</span>`:d}
    </button>`}_segment(e,s,i,o,r,c,a){return m`<div class="vseg" role="group" aria-label=${i}>
      ${e.map(l=>m`<button
            type="button"
            class=${l===s?"selected":""}
            aria-pressed=${String(l===s)}
            aria-label=${o(l)}
            ?disabled=${a}
            @click=${()=>c(l)}
          >
            ${r(l)}
          </button>`)}
    </div>`}get _deviceName(){let e=this._ids.fan,s=e?this.hass?.states[e]:void 0;return s&&this.hass?.formatEntityName(s,{type:"device"})||"Airfi"}_slotKey(e){let s=this._config?.[e],i=this.hass;if(!s||!i)return d;let o=i.states[s],r=this._config?.[`${e}_name`],c=o?Ht(i,o,r):typeof r=="string"&&r?r:s,a=m`<ha-state-icon .hass=${i} .stateObj=${o}></ha-state-icon>`,[l]=s.split(".");if(l==="sensor"){let h=()=>this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:s},bubbles:!0,composed:!0}));return this._key(h,a,c,{disabled:!o,value:o?i.formatEntityState(o):void 0})}let p=o?.state==="on";return this._key(()=>void i.callService(l,"toggle",{entity_id:s}),a,c,{cls:l==="switch"?"switch":void 0,on:p,pressed:p,disabled:!this._available(s)})}get _readouts(){return(this._config?.readouts??[]).flatMap(e=>{let s=this._available(e.entity);return s?[[e,s]]:[]})}get _hasMiddle(){return!!(this._config?.top||this._config?.bottom)||this._config?.show_name!==!1||this._config?.show_status!==!1||this._readouts.length>0}_center(){let e=this.hass,s=this._readouts;return m`<div class="center">
      ${this._config?.show_name!==!1?m`<span class="name">${this._config?.name||this._deviceName}</span>`:d}
      ${this._config?.show_status!==!1?m`<span class="status">${this._statusText()}</span>`:d}
      ${s.length?m`<dl class="readouts">
            ${s.map(([i,o])=>m`<dt>${e&&Ht(e,o,i.name)}</dt>
                  <dd>${e?.formatEntityState(o)}</dd>`)}
          </dl>`:d}
    </div>`}render(){let e=this._t;if(!this.hass||!this._config?.device||!this._ids.fan)return m`<ha-card><div class="card note">${e.noDevice}</div></ha-card>`;let s=this._state("fan"),i=this._speed,o=this._speedCount,r=this._away,c=this._state("boost")!==void 0,a=this._boostOption,l=this._boostOptions.filter(u=>u!==B).reverse(),p=Array.from({length:o},(u,f)=>o-f),h=this._hasMiddle;return m`<ha-card>
      <div class="card">
        <div class="panel ${h?"":"no-middle"}">
          <div class="cell">
            ${this._key(()=>this._step(1),"mdi:fan-chevron-up",e.faster,{spoken:e.fasterSpoken,disabled:!s||i===o})}
          </div>
          ${h?m`<div class="cell">${this._slotKey("top")}</div>`:d}
          <div class="cell">
            ${this._key(()=>this._call(r?"turn_on":"turn_off","fan"),"mdi:home-export-outline",e.away,{on:r,pressed:r,disabled:!s})}
          </div>

          <div class="column">
            ${this._segment(p,i,e.speedGroup,e.speed,String,u=>this._setSpeed(u),!s)}
          </div>
          ${h?this._center():d}
          <div class="column ${c?"":"dim"}">
            ${this._segment(l,a,e.boost,u=>e.boostMinutes(Number(u)),u=>m`${u}<small>min</small>`,u=>this._setBoost(a===u?B:u),!c)}
          </div>

          <div class="cell">
            ${this._key(()=>this._step(-1),"mdi:fan-chevron-down",e.slower,{spoken:e.slowerSpoken,disabled:!s||i===1})}
          </div>
          ${h?m`<div class="cell">${this._slotKey("bottom")}</div>`:d}
          <div class="cell ${c?"":"dim"}">
            ${this._key(()=>this._cycleBoost(),"mdi:fan-plus",e.boost,{on:Number(a)>0,disabled:!c})}
          </div>
          ${c?d:m`<div class="note">${e.noBoost}</div>`}
        </div>
      </div>
    </ha-card>`}};customElements.define(k,lt);window.customCards=window.customCards??[];window.customCards.push({type:k,name:"Airfi",description:z(document.documentElement.lang).cardDescription,preview:!0});
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
