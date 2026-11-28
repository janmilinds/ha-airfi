var R=globalThis,H=R.ShadowRoot&&(R.ShadyCSS===void 0||R.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,D=Symbol(),nt=new WeakMap,x=class{constructor(t,e,s){if(this._$cssResult$=!0,s!==D)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o,e=this.t;if(H&&t===void 0){let s=e!==void 0&&e.length===1;s&&(t=nt.get(e)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),s&&nt.set(e,t))}return t}toString(){return this.cssText}},ot=n=>new x(typeof n=="string"?n:n+"",void 0,D),W=(n,...t)=>{let e=n.length===1?n[0]:t.reduce((s,i,o)=>s+(r=>{if(r._$cssResult$===!0)return r.cssText;if(typeof r=="number")return r;throw Error("Value passed to 'css' function must be a 'css' function result: "+r+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+n[o+1],n[0]);return new x(e,n,D)},rt=(n,t)=>{if(H)n.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let e of t){let s=document.createElement("style"),i=R.litNonce;i!==void 0&&s.setAttribute("nonce",i),s.textContent=e.cssText,n.appendChild(s)}},F=H?n=>n:n=>n instanceof CSSStyleSheet?(t=>{let e="";for(let s of t.cssRules)e+=s.cssText;return ot(e)})(n):n;var{is:kt,defineProperty:xt,getOwnPropertyDescriptor:Et,getOwnPropertyNames:Ct,getOwnPropertySymbols:zt,getPrototypeOf:Nt}=Object,M=globalThis,at=M.trustedTypes,Tt=at?at.emptyScript:"",Pt=M.reactiveElementPolyfillSupport,E=(n,t)=>n,V={toAttribute(n,t){switch(t){case Boolean:n=n?Tt:null;break;case Object:case Array:n=n==null?n:JSON.stringify(n)}return n},fromAttribute(n,t){let e=n;switch(t){case Boolean:e=n!==null;break;case Number:e=n===null?null:Number(n);break;case Object:case Array:try{e=JSON.parse(n)}catch{e=null}}return e}},ct=(n,t)=>!kt(n,t),lt={attribute:!0,type:String,converter:V,reflect:!1,useDefault:!1,hasChanged:ct};Symbol.metadata??=Symbol("metadata"),M.litPropertyMetadata??=new WeakMap;var f=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=lt){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){let s=Symbol(),i=this.getPropertyDescriptor(t,s,e);i!==void 0&&xt(this.prototype,t,i)}}static getPropertyDescriptor(t,e,s){let{get:i,set:o}=Et(this.prototype,t)??{get(){return this[e]},set(r){this[e]=r}};return{get:i,set(r){let c=i?.call(this);o?.call(this,r),this.requestUpdate(t,c,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??lt}static _$Ei(){if(this.hasOwnProperty(E("elementProperties")))return;let t=Nt(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(E("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(E("properties"))){let e=this.properties,s=[...Ct(e),...zt(e)];for(let i of s)this.createProperty(i,e[i])}let t=this[Symbol.metadata];if(t!==null){let e=litPropertyMetadata.get(t);if(e!==void 0)for(let[s,i]of e)this.elementProperties.set(s,i)}this._$Eh=new Map;for(let[e,s]of this.elementProperties){let i=this._$Eu(e,s);i!==void 0&&this._$Eh.set(i,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let e=[];if(Array.isArray(t)){let s=new Set(t.flat(1/0).reverse());for(let i of s)e.unshift(F(i))}else t!==void 0&&e.push(F(t));return e}static _$Eu(t,e){let s=e.attribute;return s===!1?void 0:typeof s=="string"?s:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,e=this.constructor.elementProperties;for(let s of e.keys())this.hasOwnProperty(s)&&(t.set(s,this[s]),delete this[s]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return rt(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,s){this._$AK(t,s)}_$ET(t,e){let s=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,s);if(i!==void 0&&s.reflect===!0){let o=(s.converter?.toAttribute!==void 0?s.converter:V).toAttribute(e,s.type);this._$Em=t,o==null?this.removeAttribute(i):this.setAttribute(i,o),this._$Em=null}}_$AK(t,e){let s=this.constructor,i=s._$Eh.get(t);if(i!==void 0&&this._$Em!==i){let o=s.getPropertyOptions(i),r=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:V;this._$Em=i;let c=r.fromAttribute(e,o.type);this[i]=c??this._$Ej?.get(i)??c,this._$Em=null}}requestUpdate(t,e,s,i=!1,o){if(t!==void 0){let r=this.constructor;if(i===!1&&(o=this[t]),s??=r.getPropertyOptions(t),!((s.hasChanged??ct)(o,e)||s.useDefault&&s.reflect&&o===this._$Ej?.get(t)&&!this.hasAttribute(r._$Eu(t,s))))return;this.C(t,e,s)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,e,{useDefault:s,reflect:i,wrapped:o},r){s&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,r??e??this[t]),o!==!0||r!==void 0)||(this._$AL.has(t)||(this.hasUpdated||s||(e=void 0),this._$AL.set(t,e)),i===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,o]of this._$Ep)this[i]=o;this._$Ep=void 0}let s=this.constructor.elementProperties;if(s.size>0)for(let[i,o]of s){let{wrapped:r}=o,c=this[i];r!==!0||this._$AL.has(i)||c===void 0||this.C(i,void 0,o,c)}}let t=!1,e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(s=>s.hostUpdate?.()),this.update(e)):this._$EM()}catch(s){throw t=!1,this._$EM(),s}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(t){}firstUpdated(t){}};f.elementStyles=[],f.shadowRootOptions={mode:"open"},f[E("elementProperties")]=new Map,f[E("finalized")]=new Map,Pt?.({ReactiveElement:f}),(M.reactiveElementVersions??=[]).push("2.1.2");var Q=globalThis,dt=n=>n,j=Q.trustedTypes,ht=j?j.createPolicy("lit-html",{createHTML:n=>n}):void 0,_t="$lit$",_=`lit$${Math.random().toFixed(9).slice(2)}$`,yt="?"+_,Ot=`<${yt}>`,$=document,z=()=>$.createComment(""),N=n=>n===null||typeof n!="object"&&typeof n!="function",X=Array.isArray,Rt=n=>X(n)||typeof n?.[Symbol.iterator]=="function",K=`[ 	
\f\r]`,C=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,pt=/-->/g,ut=/>/g,v=RegExp(`>|${K}(?:([^\\s"'>=/]+)(${K}*=${K}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),mt=/'/g,ft=/"/g,vt=/^(?:script|style|textarea|title)$/i,tt=n=>(t,...e)=>({_$litType$:n,strings:t,values:e}),p=tt(1),Zt=tt(2),Jt=tt(3),w=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),gt=new WeakMap,b=$.createTreeWalker($,129);function bt(n,t){if(!X(n)||!n.hasOwnProperty("raw"))throw Error("invalid template strings array");return ht!==void 0?ht.createHTML(t):t}var Ht=(n,t)=>{let e=n.length-1,s=[],i,o=t===2?"<svg>":t===3?"<math>":"",r=C;for(let c=0;c<e;c++){let a=n[c],h,u,d=-1,m=0;for(;m<a.length&&(r.lastIndex=m,u=r.exec(a),u!==null);)m=r.lastIndex,r===C?u[1]==="!--"?r=pt:u[1]!==void 0?r=ut:u[2]!==void 0?(vt.test(u[2])&&(i=RegExp("</"+u[2],"g")),r=v):u[3]!==void 0&&(r=v):r===v?u[0]===">"?(r=i??C,d=-1):u[1]===void 0?d=-2:(d=r.lastIndex-u[2].length,h=u[1],r=u[3]===void 0?v:u[3]==='"'?ft:mt):r===ft||r===mt?r=v:r===pt||r===ut?r=C:(r=v,i=void 0);let g=r===v&&n[c+1].startsWith("/>")?" ":"";o+=r===C?a+Ot:d>=0?(s.push(h),a.slice(0,d)+_t+a.slice(d)+_+g):a+_+(d===-2?c:g)}return[bt(n,o+(n[e]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),s]},T=class n{constructor({strings:t,_$litType$:e},s){let i;this.parts=[];let o=0,r=0,c=t.length-1,a=this.parts,[h,u]=Ht(t,e);if(this.el=n.createElement(h,s),b.currentNode=this.el.content,e===2||e===3){let d=this.el.content.firstChild;d.replaceWith(...d.childNodes)}for(;(i=b.nextNode())!==null&&a.length<c;){if(i.nodeType===1){if(i.hasAttributes())for(let d of i.getAttributeNames())if(d.endsWith(_t)){let m=u[r++],g=i.getAttribute(d).split(_),O=/([.?@])?(.*)/.exec(m);a.push({type:1,index:o,name:O[2],strings:g,ctor:O[1]==="."?G:O[1]==="?"?Z:O[1]==="@"?J:A}),i.removeAttribute(d)}else d.startsWith(_)&&(a.push({type:6,index:o}),i.removeAttribute(d));if(vt.test(i.tagName)){let d=i.textContent.split(_),m=d.length-1;if(m>0){i.textContent=j?j.emptyScript:"";for(let g=0;g<m;g++)i.append(d[g],z()),b.nextNode(),a.push({type:2,index:++o});i.append(d[m],z())}}}else if(i.nodeType===8)if(i.data===yt)a.push({type:2,index:o});else{let d=-1;for(;(d=i.data.indexOf(_,d+1))!==-1;)a.push({type:7,index:o}),d+=_.length-1}o++}}static createElement(t,e){let s=$.createElement("template");return s.innerHTML=t,s}};function S(n,t,e=n,s){if(t===w)return t;let i=s!==void 0?e._$Co?.[s]:e._$Cl,o=N(t)?void 0:t._$litDirective$;return i?.constructor!==o&&(i?._$AO?.(!1),o===void 0?i=void 0:(i=new o(n),i._$AT(n,e,s)),s!==void 0?(e._$Co??=[])[s]=i:e._$Cl=i),i!==void 0&&(t=S(n,i._$AS(n,t.values),i,s)),t}var q=class{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:e},parts:s}=this._$AD,i=(t?.creationScope??$).importNode(e,!0);b.currentNode=i;let o=b.nextNode(),r=0,c=0,a=s[0];for(;a!==void 0;){if(r===a.index){let h;a.type===2?h=new P(o,o.nextSibling,this,t):a.type===1?h=new a.ctor(o,a.name,a.strings,this,t):a.type===6&&(h=new Y(o,this,t)),this._$AV.push(h),a=s[++c]}r!==a?.index&&(o=b.nextNode(),r++)}return b.currentNode=$,i}p(t){let e=0;for(let s of this._$AV)s!==void 0&&(s.strings!==void 0?(s._$AI(t,s,e),e+=s.strings.length-2):s._$AI(t[e])),e++}},P=class n{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,s,i){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=s,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,e=this._$AM;return e!==void 0&&t?.nodeType===11&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=S(this,t,e),N(t)?t===l||t==null||t===""?(this._$AH!==l&&this._$AR(),this._$AH=l):t!==this._$AH&&t!==w&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):Rt(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==l&&N(this._$AH)?this._$AA.nextSibling.data=t:this.T($.createTextNode(t)),this._$AH=t}$(t){let{values:e,_$litType$:s}=t,i=typeof s=="number"?this._$AC(t):(s.el===void 0&&(s.el=T.createElement(bt(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===i)this._$AH.p(e);else{let o=new q(i,this),r=o.u(this.options);o.p(e),this.T(r),this._$AH=o}}_$AC(t){let e=gt.get(t.strings);return e===void 0&&gt.set(t.strings,e=new T(t)),e}k(t){X(this._$AH)||(this._$AH=[],this._$AR());let e=this._$AH,s,i=0;for(let o of t)i===e.length?e.push(s=new n(this.O(z()),this.O(z()),this,this.options)):s=e[i],s._$AI(o),i++;i<e.length&&(this._$AR(s&&s._$AB.nextSibling,i),e.length=i)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){let s=dt(t).nextSibling;dt(t).remove(),t=s}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},A=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,s,i,o){this.type=1,this._$AH=l,this._$AN=void 0,this.element=t,this.name=e,this._$AM=i,this.options=o,s.length>2||s[0]!==""||s[1]!==""?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=l}_$AI(t,e=this,s,i){let o=this.strings,r=!1;if(o===void 0)t=S(this,t,e,0),r=!N(t)||t!==this._$AH&&t!==w,r&&(this._$AH=t);else{let c=t,a,h;for(t=o[0],a=0;a<o.length-1;a++)h=S(this,c[s+a],e,a),h===w&&(h=this._$AH[a]),r||=!N(h)||h!==this._$AH[a],h===l?t=l:t!==l&&(t+=(h??"")+o[a+1]),this._$AH[a]=h}r&&!i&&this.j(t)}j(t){t===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},G=class extends A{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===l?void 0:t}},Z=class extends A{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==l)}},J=class extends A{constructor(t,e,s,i,o){super(t,e,s,i,o),this.type=5}_$AI(t,e=this){if((t=S(this,t,e,0)??l)===w)return;let s=this._$AH,i=t===l&&s!==l||t.capture!==s.capture||t.once!==s.once||t.passive!==s.passive,o=t!==l&&(s===l||i);i&&this.element.removeEventListener(this.name,this,s),o&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},Y=class{constructor(t,e,s){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(t){S(this,t)}};var Mt=Q.litHtmlPolyfillSupport;Mt?.(T,P),(Q.litHtmlVersions??=[]).push("3.3.3");var $t=(n,t,e)=>{let s=e?.renderBefore??t,i=s._$litPart$;if(i===void 0){let o=e?.renderBefore??null;s._$litPart$=i=new P(t.insertBefore(z(),o),o,void 0,e??{})}return i._$AI(n),i};var et=globalThis,y=class extends f{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=$t(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return w}};y._$litElement$=!0,y.finalized=!0,et.litElementHydrateSupport?.({LitElement:y});var jt=et.litElementPolyfillSupport;jt?.({LitElement:y});(et.litElementVersions??=[]).push("4.2.2");var U=["name","status","supply","setpoint","extract","outdoor","exhaust","humidity"],wt={faster:"Speed up",slower:"Slow down",fasterSpoken:"Speed up",slowerSpoken:"Slow down",fireplace:"Fireplace",sauna:"Sauna",away:"Away",boost:"Boost",speedGroup:"Speed",cardDescription:"Control the ventilation as on the device's own panel",speed:n=>`Speed ${n}`,boostLeft:n=>`Boost ${n} min`,boostMinutes:n=>`Boost for ${n} minutes`,noBoost:"This device does not support boost",noDevice:"Choose an Airfi device in the card settings",editor:{device:"Airfi device",name:"Name in the middle",nameHelper:"Leave empty to show the device's name.",top:"Upper middle slot",top_name:"Upper slot name",bottom:"Lower middle slot",bottom_name:"Lower slot name",slotHelper:"Lists the Airfi switches and sensors that are enabled: a switch turns on and off, a sensor shows its value. Fireplace function, Sauna function and Boosted cooling are disabled until you enable them on the device's page.",labels:"Button names",center:"Shown in the middle"},center:{name:"Name",status:"Status",supply:"Supply air",setpoint:"Supply air temperature setting",extract:"Extract air",outdoor:"Outdoor air",exhaust:"Exhaust air",humidity:"Humidity"},readout:{supply:"Supply",setpoint:"Setting",extract:"Extract",outdoor:"Outdoor",exhaust:"Exhaust",humidity:"Humidity"}},Ut={faster:"Lis\xE4\xE4",slower:"V\xE4henn\xE4",fasterSpoken:"Lis\xE4\xE4 nopeutta",slowerSpoken:"V\xE4henn\xE4 nopeutta",fireplace:"Takka",sauna:"Sauna",away:"Poissa",boost:"Tehostus",speedGroup:"Nopeus",cardDescription:"Ohjaa ilmanvaihtoa kuten laitteen omalla ohjauspaneelilla",speed:n=>`Nopeus ${n}`,boostLeft:n=>`Tehostus ${n} min`,boostMinutes:n=>`Tehostus ${n} minuutiksi`,noBoost:"T\xE4m\xE4 laite ei tue tehostusta",noDevice:"Valitse Airfi-laite kortin asetuksista",editor:{device:"Airfi-laite",name:"Keskell\xE4 n\xE4kyv\xE4 nimi",nameHelper:"J\xE4t\xE4 tyhj\xE4ksi, niin kortti n\xE4ytt\xE4\xE4 laitteen nimen.",top:"Ylempi keskipaikka",top_name:"Ylemm\xE4n keskipaikan nimi",bottom:"Alempi keskipaikka",bottom_name:"Alemman keskipaikan nimi",slotHelper:"Listassa ovat k\xE4yt\xF6ss\xE4 olevat Airfi-kytkimet ja -anturit: kytkin kytket\xE4\xE4n p\xE4\xE4lle ja pois, anturista n\xE4ytet\xE4\xE4n arvo. Takkatoiminto, Saunatoiminto ja Tehostettu viilennys ovat poissa k\xE4yt\xF6st\xE4, kunnes otat ne k\xE4ytt\xF6\xF6n laitteen sivulla.",labels:"Painikkeiden nimet",center:"Keskell\xE4 n\xE4ytett\xE4v\xE4t tiedot"},center:{name:"Nimi",status:"Tila",supply:"Tuloilma",setpoint:"Tuloilman asetusl\xE4mp\xF6tila",extract:"Poistoilma",outdoor:"Ulkoilma",exhaust:"J\xE4teilma",humidity:"Kosteus"},readout:{supply:"Tuloilma",setpoint:"Asetus",extract:"Poistoilma",outdoor:"Ulkoilma",exhaust:"J\xE4teilma",humidity:"Kosteus"}},Lt={faster:"\xD6ka hastigheten",slower:"S\xE4nk hastigheten",fasterSpoken:"\xD6ka hastigheten",slowerSpoken:"S\xE4nk hastigheten",fireplace:"Eldstad",sauna:"Bastu",away:"Borta",boost:"Forcering",speedGroup:"Hastighet",cardDescription:"Styr ventilationen som fr\xE5n enhetens egen panel",speed:n=>`Hastighet ${n}`,boostLeft:n=>`Forcering ${n} min`,boostMinutes:n=>`Forcering i ${n} minuter`,noBoost:"Den h\xE4r enheten st\xF6der inte forcering",noDevice:"V\xE4lj en Airfi-enhet i kortets inst\xE4llningar",editor:{device:"Airfi-enhet",name:"Namn i mitten",nameHelper:"L\xE4mna tomt f\xF6r att visa enhetens namn.",top:"\xD6vre mittplats",top_name:"Namn i \xF6vre mittplatsen",bottom:"Nedre mittplats",bottom_name:"Namn i nedre mittplatsen",slotHelper:"Listan visar de Airfi-brytare och -sensorer som \xE4r aktiverade: en brytare sl\xE5s p\xE5 och av, en sensor visar sitt v\xE4rde. Brast\xE4ndningsfunktion, Bastufunktion och F\xF6rb\xE4ttrad kylning \xE4r inaktiverade tills du aktiverar dem p\xE5 enhetens sida.",labels:"Knappnamn",center:"Visas i mitten"},center:{name:"Namn",status:"Status",supply:"Tilluft",setpoint:"Inst\xE4lld tilluftstemperatur",extract:"Fr\xE5nluft",outdoor:"Uteluft",exhaust:"Avluft",humidity:"Fuktighet"},readout:{supply:"Tilluft",setpoint:"Inst\xE4llt",extract:"Fr\xE5nluft",outdoor:"Uteluft",exhaust:"Avluft",humidity:"Fuktighet"}},Bt={faster:"Zwi\u0119ksz pr\u0119dko\u015B\u0107",slower:"Zmniejsz pr\u0119dko\u015B\u0107",fasterSpoken:"Zwi\u0119ksz pr\u0119dko\u015B\u0107",slowerSpoken:"Zmniejsz pr\u0119dko\u015B\u0107",fireplace:"Kominek",sauna:"Sauna",away:"Poza domem",boost:"Intensywna wentylacja",speedGroup:"Pr\u0119dko\u015B\u0107",cardDescription:"Steruj wentylacj\u0105 jak z panelu urz\u0105dzenia",speed:n=>`Pr\u0119dko\u015B\u0107 ${n}`,boostLeft:n=>`Intensywna wentylacja ${n} min`,boostMinutes:n=>`Intensywna wentylacja przez ${n} minut`,noBoost:"To urz\u0105dzenie nie obs\u0142uguje intensywnej wentylacji",noDevice:"Wybierz urz\u0105dzenie Airfi w ustawieniach karty",editor:{device:"Urz\u0105dzenie Airfi",name:"Nazwa na \u015Brodku",nameHelper:"Pozostaw puste, aby pokaza\u0107 nazw\u0119 urz\u0105dzenia.",top:"G\xF3rne miejsce \u015Brodkowe",top_name:"Nazwa g\xF3rnego miejsca",bottom:"Dolne miejsce \u015Brodkowe",bottom_name:"Nazwa dolnego miejsca",slotHelper:"Lista zawiera w\u0142\u0105czone prze\u0142\u0105czniki i czujniki Airfi: prze\u0142\u0105cznik w\u0142\u0105cza i wy\u0142\u0105cza, czujnik pokazuje swoj\u0105 warto\u015B\u0107. Funkcja kominka, Funkcja sauny i Wzmocnione ch\u0142odzenie s\u0105 wy\u0142\u0105czone, dop\xF3ki nie w\u0142\u0105czysz ich na stronie urz\u0105dzenia.",labels:"Nazwy przycisk\xF3w",center:"Pokazywane na \u015Brodku"},center:{name:"Nazwa",status:"Stan",supply:"Powietrze nawiewane",setpoint:"Nastawa nawiewu",extract:"Powietrze wyci\u0105gane",outdoor:"Powietrze zewn\u0119trzne",exhaust:"Powietrze wywiewane",humidity:"Wilgotno\u015B\u0107"},readout:{supply:"Nawiew",setpoint:"Nastawa",extract:"Wyci\u0105g",outdoor:"Zewn\u0105trz",exhaust:"Wywiew",humidity:"Wilgotno\u015B\u0107"}},It={en:wt,fi:Ut,sv:Lt,pl:Bt};function L(n){let t=(n??"en").split("-")[0];return It[t]??wt}var St=W`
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
  }
  .cell.top,
  .cell.bottom {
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
    background: var(--c-primary-soft);
    color: var(--c-primary);
  }
  .key.on.fireplace {
    background: rgba(230, 81, 0, 0.15);
    color: var(--deep-orange-color, #e65100);
  }
  .key.on.sauna {
    background: rgba(198, 40, 40, 0.14);
    color: var(--red-color, #c62828);
  }
  .key.on.away {
    background: rgba(109, 76, 65, 0.16);
    color: var(--brown-color, #795548);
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
  .vseg.away button.selected {
    background: var(--secondary-text-color);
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
`;var k="airfi_home",it="airfi-home-panel-card",B=[30,60,90,120],Dt=[5,4,3,2,1],Wt={fan:["fan","fan"],fireplace:["switch","fireplace_function"],sauna:["switch","sauna_function"],boost:["select","boost_timer"],boostEnd:["sensor","boost_end"],supply:["sensor","supply_air_temperature"],setpoint:["number","supply_air_temperature_setting"],extract:["sensor","extract_air_temperature"],outdoor:["sensor","outdoor_air_temperature"],exhaust:["sensor","exhaust_air_temperature"],humidity:["sensor","relative_humidity"]},At=["switch","sensor"],Ft={fireplace_function:"fireplace",sauna_function:"sauna"},I=["name","status"],st=class extends y{static{this.styles=St}static{this.properties={hass:{attribute:!1},_config:{state:!0}}}static getConfigForm(){let t=L(document.documentElement.lang);return{schema:[{name:"device",required:!0,selector:{device:{filter:{integration:k}}}},{name:"name",selector:{text:{}}},{name:"top",selector:{entity:{filter:{integration:k,domain:At}}}},{name:"top_name",selector:{entity_name:{}},context:{entity:"top"}},{name:"bottom",selector:{entity:{filter:{integration:k,domain:At}}}},{name:"bottom_name",selector:{entity_name:{}},context:{entity:"bottom"}},{name:"labels",selector:{boolean:{}}},{name:"center",selector:{select:{multiple:!0,mode:"list",options:U.map(e=>({value:e,label:t.center[e]}))}}}],computeLabel:e=>t.editor[e.name]??e.name,computeHelper:e=>e.name==="top"?t.editor.slotHelper:e.name==="name"?t.editor.nameHelper:void 0}}static getStubConfig(t){let e=Object.values(t.entities).find(r=>r?.platform===k&&r.device_id)?.device_id,s=r=>Object.values(t.entities).find(c=>c!==void 0&&c.device_id===e&&c.platform===k&&c.translation_key===r&&t.states[c.entity_id]!==void 0)?.entity_id,i=s("fireplace_function"),o=s("sauna_function");return{type:`custom:${it}`,device:e,...i?{top:i}:{},...o?{bottom:o}:{},center:I}}setConfig(t){this._config={labels:!1,center:I,...t}}getCardSize(){return 6}getGridOptions(){return{columns:12,min_columns:this._hasMiddle?12:6,rows:6,min_rows:5}}connectedCallback(){super.connectedCallback(),this._ticker=window.setInterval(()=>{this._boostEndsAt()!==null&&this.requestUpdate()},3e4)}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this._ticker)}get _t(){return L(this.hass?.language)}_entityId(t){let e=this._config?.device;if(!this.hass||!e)return;let[s,i]=Wt[t];return Object.values(this.hass.entities).find(o=>o?.device_id===e&&o.platform===k&&o.translation_key===i&&o.entity_id.startsWith(`${s}.`))?.entity_id}_state(t){let e=this._entityId(t),s=e?this.hass?.states[e]:void 0;return s&&s.state!=="unavailable"?s:void 0}_isOn(t){return this._state(t)?.state==="on"}get _away(){return this._state("fan")?.state==="off"}get _speed(){let t=this._state("fan"),e=Number(t?.attributes.percentage);return!t||t.state!=="on"||!e?null:Math.min(5,Math.max(1,Math.round(e/20)))}_boostEndsAt(){let t=this._state("boostEnd"),e=t?Date.parse(t.state):NaN;return Number.isNaN(e)?null:e}get _boostLeft(){let t=this._boostEndsAt();return t!==null?Math.max(0,Math.ceil((t-Date.now())/6e4)):this._boostOption}get _boostOption(){return Number.parseInt(this._state("boost")?.state??"",10)||0}_call(t,e,s,i={}){let o=this._entityId(s);!this.hass||!o||this.hass.callService(t,e,{entity_id:o,...i})}_setSpeed(t){this._call("fan","set_percentage","fan",{percentage:t*20})}_step(t){let e=this._speed;if(this._away||e===null){this._call("fan","turn_on","fan");return}this._setSpeed(Math.min(5,Math.max(1,e+t)))}_toggleAway(){this._call("fan",this._away?"turn_on":"turn_off","fan")}_setBoost(t){this._call("select","select_option","boost",{option:String(t)})}_cycleBoost(){let t=this._boostOption,e=B.indexOf(t);this._setBoost(e===B.length-1?0:B[e+1])}_pickBoost(t){this._setBoost(this._boostOption===t?0:t)}_statusText(){let t=this._t,e=this._speed,s=[this._away?t.away:e!==null?t.speed(e):""];this._isOn("fireplace")&&s.push(t.fireplace),this._isOn("sauna")&&s.push(t.sauna);let i=this._boostLeft;return i>0&&s.push(t.boostLeft(i)),s.filter(Boolean).join(" \xB7 ")}_key(t,e,s,i={}){return p`<button
      type="button"
      class="key ${i.cls??""} ${i.on?"on":""}"
      aria-label=${i.value===void 0?i.spoken??s:`${s}: ${i.value}`}
      aria-pressed=${i.pressed===void 0?l:String(i.pressed)}
      ?disabled=${i.disabled??!1}
      @click=${t}
    >
      <span class="main">
        ${typeof e=="string"?p`<ha-icon .icon=${e}></ha-icon>`:e}
        ${i.value===void 0?l:p`<span class="value">${i.value}</span>`}
      </span>
      ${this._config?.labels?p`<span class="label">${s}</span>`:l}
    </button>`}get _deviceName(){let t=this._config?.device?this.hass?.devices[this._config.device]:void 0;return t?.name_by_user||t?.name||"Airfi"}_slotLabel(t,e,s){if(e&&this.hass?.formatEntityName)return this.hass.formatEntityName(e,s??{type:"entity"});if(typeof s=="string")return s;let i=String(e?.attributes.friendly_name??t),o=`${this._deviceName} `;return i.startsWith(o)?i.slice(o.length):i}_slotKey(t){let e=this._config?.[t],s=this.hass;if(!e||!s)return l;let i=s.states[e],o=i?.state==="on",r=this._slotLabel(e,i,this._config?.[`${t}_name`]),c=p`<ha-state-icon .hass=${s} .stateObj=${i}></ha-state-icon>`,[a]=e.split(".");if(a==="sensor"){let h=()=>this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:e},bubbles:!0,composed:!0}));return this._key(h,c,r,{cls:"readout",disabled:!i,value:i?s.formatEntityState?.(i)??i.state:void 0})}return this._key(()=>void s.callService(a,"toggle",{entity_id:e}),c,r,{cls:Ft[s.entities[e]?.translation_key??""],on:o,pressed:o,disabled:!i||i.state==="unavailable"})}_center(){let t=new Set(this._config?.center??I),e=this._t,s=U.filter(i=>i!=="name"&&i!=="status"&&t.has(i)).map(i=>[i,this._state(i)]).filter(([,i])=>i!==void 0);return p`<div class="center">
      ${t.has("name")?p`<span class="name">${this._config?.name||this._deviceName}</span>`:l}
      ${t.has("status")?p`<span class="status">${this._statusText()}</span>`:l}
      ${s.length?p`<dl class="readouts">
            ${s.map(([i,o])=>p`<dt>${e.readout[i]}</dt>
                  <dd>${this.hass?.formatEntityState?.(o)??o.state}</dd>`)}
          </dl>`:l}
    </div>`}_speedColumn(){let t=this._away?null:this._speed,e=this._t;return p`<div class="column">
      <div class="vseg ${this._away?"away":""}" role="group" aria-label=${e.speedGroup}>
        ${Dt.map(s=>p`<button
              type="button"
              class=${s===t?"selected":""}
              aria-pressed=${String(s===t)}
              aria-label=${e.speed(s)}
              ?disabled=${!this._state("fan")}
              @click=${()=>this._setSpeed(s)}
            >
              ${s}
            </button>`)}
      </div>
    </div>`}_boostColumn(t){let e=this._boostOption,s=[...B].reverse(),i=this._t;return p`<div class="column ${t?"":"dim"}">
      <div class="vseg" role="group" aria-label=${i.boost}>
        ${s.map(o=>p`<button
              type="button"
              class=${o===e?"selected":""}
              aria-pressed=${String(o===e)}
              aria-label=${i.boostMinutes(o)}
              ?disabled=${!t}
              @click=${()=>this._pickBoost(o)}
            >
              ${o}<small>min</small>
            </button>`)}
      </div>
    </div>`}get _hasMiddle(){let t=new Set(this._config?.center??I);return!!(this._config?.top||this._config?.bottom)||t.has("name")||t.has("status")||U.some(e=>e!=="name"&&e!=="status"&&t.has(e)&&this._state(e))}render(){let t=this._t;if(!this.hass||!this._config?.device||!this._entityId("fan"))return p`<ha-card><div class="card note">${t.noDevice}</div></ha-card>`;let e=this._state("fan"),s=this._speed,i=this._away,o=this._state("boost")!==void 0,r=this._hasMiddle;return p`<ha-card>
      <div class="card">
        <div class="panel ${r?"":"no-middle"}">
          <div class="cell top">
            ${this._key(()=>this._step(1),"mdi:fan-plus",t.faster,{spoken:t.fasterSpoken,disabled:!e||!i&&s===5})}
          </div>
          ${r?p`<div class="cell top">${this._slotKey("top")}</div>`:l}
          <div class="cell top">
            ${this._key(()=>this._toggleAway(),"mdi:briefcase",t.away,{cls:"away",on:i,pressed:i,disabled:!e})}
          </div>

          ${this._speedColumn()} ${r?this._center():l} ${this._boostColumn(o)}

          <div class="cell bottom">
            ${this._key(()=>this._step(-1),"mdi:fan-minus",t.slower,{spoken:t.slowerSpoken,disabled:!e||!i&&s===1})}
          </div>
          ${r?p`<div class="cell bottom">${this._slotKey("bottom")}</div>`:l}
          <div class="cell bottom ${o?"":"dim"}">
            ${this._key(()=>this._cycleBoost(),"mdi:chevron-double-up",t.boost,{on:this._boostOption>0,disabled:!o})}
          </div>
          ${o?l:p`<div class="note">${t.noBoost}</div>`}
        </div>
      </div>
    </ha-card>`}};customElements.define(it,st);window.customCards=window.customCards??[];window.customCards.push({type:it,name:"Airfi",description:L(document.documentElement.lang).cardDescription,preview:!0});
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
