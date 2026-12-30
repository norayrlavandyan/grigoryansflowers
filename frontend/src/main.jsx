import React,{useCallback,useEffect,useMemo,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Flower2,Search,Heart,ShoppingBag,UserRound,Truck,MapPin,ChevronDown,ChevronRight,ArrowRight,Plus,Minus,X,Menu,CheckCircle2,Package,ShoppingCart,Globe,Leaf,Gift,SlidersHorizontal,RefreshCw} from 'lucide-react';
import {languages} from './i18n';
import './style.css';

const read=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}};
const write=(key,value)=>{try{localStorage.setItem(key,JSON.stringify(value))}catch{}};
const csrf=()=>document.cookie.split('; ').find(v=>v.startsWith('csrftoken='))?.split('=')[1]||'';
async function api(path,body){
  let r=await fetch('/api/'+path,{method:body===undefined?'GET':'POST',credentials:'same-origin',headers:body===undefined?{}:{'Content-Type':'application/json','X-CSRFToken':csrf()},body:body===undefined?undefined:JSON.stringify(body)});
  let data=await r.json().catch(()=>({error:'generic'}));
  if(!r.ok)throw data;
  return data;
}
const uuid=()=>crypto.randomUUID?.()||'10000000-1000-4000-8000-100000000000'.replace(/[018]/g,c=>(Number(c)^crypto.getRandomValues(new Uint8Array(1))[0] & 15 >> Number(c)/4).toString(16));
const money=n=>new Intl.NumberFormat('en-US').format(n)+' ֏';
const demoSheet=import.meta.env.BASE_URL+'demo/bouquets.png';
function Photo({product,index=0,className=''}) {
  if(product?.image) return <img className={'photo '+className} src={product.image} alt={product.name?.en||''} loading="lazy"/>;
  const cell=product?.demo_image??index;
  if(product && product.demo_image==null) return <div className={'photo fallback '+className}><Flower2 size={54}/></div>;
  return <div role="img" aria-label={product?.name?.en||'Illustrative bouquet'} className={'photo sample '+className} style={{backgroundImage:'url('+demoSheet+')',backgroundPosition:(cell%3)*50+'% '+Math.floor(cell/3)*100+'%'}}/>;
}
function Modal({children,title,onClose,wide=false}){
  const ref=useRef(null);
  useEffect(()=>{const prev=document.activeElement;ref.current?.focus();const old=document.body.style.overflow;document.body.style.overflow='hidden';function esc(e){if(e.key==='Escape')onClose();if(e.key==='Tab'){const nodes=ref.current?.querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),select,textarea,[tabindex="0"]');if(!nodes?.length)return;const first=nodes[0],last=nodes[nodes.length-1];if(e.shiftKey&&(document.activeElement===first||document.activeElement===ref.current)){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}}window.addEventListener('keydown',esc);return()=>{document.body.style.overflow=old;window.removeEventListener('keydown',esc);prev?.focus()}},[onClose]);
  return <div className="overlay" onMouseDown={e=>{if(e.target===e.currentTarget)onClose()}}><section ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} className={'modal '+(wide?'wide':'')}><div className="modal-head"><h2>{title}</h2><button className="icon-btn" aria-label="Close" onClick={onClose}><X/></button></div>{children}</section></div>
}
function App(){
  const [lang,setLang]=useState(()=>languages[read('gf-lang','hy')]?read('gf-lang','hy'):'hy');
  const t=languages[lang], local=v=>v?.[lang]||v?.en||'';
  const [data,setData]=useState(null),[failure,setFailure]=useState(false),[user,setUser]=useState(null);
  const [query,setQuery]=useState(''),[category,setCategory]=useState('all'),[sort,setSort]=useState('featured');
  const [cart,setCart]=useState(()=>read('gf-cart',{})),[favorites,setFavorites]=useState(()=>read('gf-favs',[]));
  const [modal,setModal]=useState(null),[selected,setSelected]=useState(null),[detailImage,setDetailImage]=useState(null),[authMode,setAuthMode]=useState('login');
  const [order,setOrder]=useState(null),[orders,setOrders]=useState([]),[error,setError]=useState(''),[busy,setBusy]=useState(false),[toast,setToast]=useState('');
  const [fulfillment,setFulfillment]=useState('delivery'),[payment,setPayment]=useState('cash');
  const [requestId,setRequestId]=useState(()=>uuid());
  const [mobileMenu,setMobileMenu]=useState(false);
  const catalogRef=useRef(null);
  const store=data?.store||{};
  const products=data?.products||[], cats=data?.categories||[];
  const load=useCallback(()=>{setFailure(false);api('catalog/').then(setData).catch(()=>setFailure(true));api('session/').then(x=>setUser(x.user)).catch(()=>{})},[]);
  useEffect(()=>{load();const token=new URLSearchParams(location.search).get('order');if(token){api('orders/'+encodeURIComponent(token)+'/').then(o=>{setOrder(o);setModal('order')}).catch(()=>setToast('generic'))}},[load]);
  useEffect(()=>{write('gf-lang',lang);document.documentElement.lang=lang},[lang]);
  useEffect(()=>write('gf-cart',cart),[cart]);useEffect(()=>write('gf-favs',favorites),[favorites]);
  useEffect(()=>{if(!toast)return;const id=setTimeout(()=>setToast(''),2800);return()=>clearTimeout(id)},[toast]);
  const close=useCallback(()=>{setModal(null);setError('')},[]);
  const open=type=>{setError('');setModal(type)};
  const browse=(cat='all')=>{setCategory(cat);setQuery('');setMobileMenu(false);catalogRef.current?.scrollIntoView({behavior:'smooth'})};
  const toggleFavorite=id=>setFavorites(old=>old.includes(id)?old.filter(x=>x!==id):[...old,id]);
  const add=p=>{const count=cart[p.id]||0;if(count>=Math.min(p.stock,20)){setToast('maxStock');return;}setCart(old=>({...old,[p.id]:count+1}));setToast('added')};
  const change=(id,delta)=>setCart(old=>{const next={...old},p=products.find(x=>x.id===id),value=(next[id]||0)+delta;if(value<=0)delete next[id];else if(p&&value<=Math.min(p.stock,20))next[id]=value;return next});
  const lines=products.filter(p=>cart[p.id]>0).map(p=>({...p,qty:cart[p.id]}));
  const count=lines.reduce((sum,p)=>sum+p.qty,0),subtotal=lines.reduce((sum,p)=>sum+p.price*p.qty,0);
  const fee=fulfillment==='delivery'?(store.delivery_fee||0):0;
  const visible=useMemo(()=>{
    let list=products.filter(p=>(category==='all'||category==='deals'&&p.old_price||category==='favorites'&&favorites.includes(p.id)||p.category===category)
      &&(!query.trim()||Object.values(p.name).concat(Object.values(p.description)).join(' ').toLowerCase().includes(query.trim().toLowerCase())));
    if(sort==='low')list.sort((a,b)=>a.price-b.price);if(sort==='high')list.sort((a,b)=>b.price-a.price);
    return list
  },[products,category,query,sort,favorites]);
  const showProduct=p=>{setSelected(p);setDetailImage(null);open('product')};
  const userAction=async()=>{if(!user){setAuthMode('login');open('auth');return}open('account');try{const r=await api('orders/');setOrders(r.orders)}catch(e){setError(e.error||'generic')}};
  async function authSubmit(e){e.preventDefault();setBusy(true);setError('');try{const body=Object.fromEntries(new FormData(e.currentTarget));const r=await api(authMode==='login'?'login/':'signup/',body);setUser(r.user);close()}catch(e){setError(e.error||'generic');setToast('');}finally{setBusy(false)}}
  const signout=async()=>{try{await api('logout/',{});setUser(null);setOrders([]);close()}catch(e){setError(e.error||'generic')}};
  async function checkout(e){e.preventDefault();setError('');setBusy(true);try{const fields=Object.fromEntries(new FormData(e.currentTarget));
    const result=await api('checkout/',{...fields,fulfillment,payment,request_id:requestId,items:lines.map(p=>({id:p.id,quantity:p.qty}))});
    setOrder(result);setCart({});setRequestId(uuid());setModal('order');load();
  }catch(e){setError(e.error||'generic');if(e.error==='out_of_stock')load()}finally{setBusy(false)}}
  async function refreshOrder(token){try{setOrder(await api('orders/'+token+'/'));open('order')}catch(e){setError(e.error||'generic')}}
  async function copyOrder(){const url=new URL(location.href);url.search='';url.searchParams.set('order',order.token);try{await navigator.clipboard.writeText(url.href);setToast('copied')}catch{window.prompt(t.saveOrder,url.href)}}
  const errorBox=error&&<p role="alert" className="error">{t[error]||t.generic}</p>;
  const renderTotals=(showFee=false)=><div className="totals"><div><span>{t.subtotal}</span><b>{money(subtotal)}</b></div>{showFee&&<div><span>{t.fee}</span><b>{money(fee)}</b></div>}<div className="total"><span>{t.total}</span><strong>{money(subtotal+(showFee?fee:0))}</strong></div></div>;
  return <>
    <header className="header">
      <div className="topline"><div className="container top-inner"><span><Truck size={15}/>{t.delivery} · {t.pickup}</span><span>{store.phone&&<a href={'tel:'+store.phone}>{store.phone}</a>}</span><div className="languages" aria-label="Language"><Globe size={15}/>{['hy','ru','en'].map(l=><button key={l} className={lang===l?'chosen':''} onClick={()=>setLang(l)}>{l==='hy'?'Հայ':l==='ru'?'РУ':'EN'}</button>)}</div></div></div>
      <div className="container header-main">
        <button className="mobile-toggle icon-btn" onClick={()=>setMobileMenu(!mobileMenu)} aria-label={t.catalog}><Menu/></button>
        <a className="brand" href="/" onClick={e=>{e.preventDefault();browse();window.scrollTo({top:0,behavior:'smooth'})}}><div className="brandmark"><Flower2 strokeWidth={1.6}/></div><div><b>GRIGORYANS</b><span>F L O W E R S</span></div></a>
        <div className="search"><Search size={21}/><input value={query} placeholder={t.search} aria-label={t.search} onChange={e=>{setQuery(e.target.value);setCategory('all')}} onKeyDown={e=>{if(e.key==='Enter')catalogRef.current?.scrollIntoView({behavior:'smooth'})}}/>{query&&<button className="icon-btn" onClick={()=>setQuery('')} aria-label={t.clear}><X size={16}/></button>}</div>
        <div className="header-actions">
          <button className="header-action" onClick={()=>browse('favorites')} aria-label={t.favorites}><Heart size={23}/><span>{t.favorites}</span>{favorites.length>0&&<i>{favorites.length}</i>}</button>
          <button className="header-action" onClick={()=>open('cart')} aria-label={t.cart}><ShoppingBag size={23}/><span>{t.cart}</span>{count>0&&<i>{count}</i>}</button>
          <button className="header-action" onClick={userAction}><UserRound size={23}/><span>{user?t.account:t.login}</span></button>
        </div>
      </div>
      <nav className={'nav '+(mobileMenu?'show':'')}><div className="container nav-inner"><button className="catalog-link" onClick={()=>browse()}><Menu size={19}/>{t.catalog}</button>{cats.map(c=><button className={category===c.id?'nav-active':''} key={c.id} onClick={()=>browse(c.id)}>{local(c.name)}</button>)}<button className="sale-link" onClick={()=>browse('deals')}>{t.deals}</button></div></nav>
    </header>
    <main className="container">
      <section className="hero">
        <div className="hero-copy"><div className="eyebrow"><Leaf size={16}/>{t.heroKicker}</div><h1>{t.heroTitle}</h1><p>{t.heroText}</p><button className="button primary hero-button" onClick={()=>browse()}>{t.shop}<ArrowRight size={19}/></button></div>
        <div className="hero-art"><div className="hero-photo"><Photo product={store.hero_image?{image:store.hero_image}:products.find(p=>p.featured&&p.image)} index={0}/></div><div className="hero-small"><Photo product={products.filter(p=>p.image)[1]} index={4}/></div></div>
      </section>
      <section className="benefits"><div><Truck/><span>{t.delivery}<small>{local(store.delivery_area)||t.deliveryNote}</small></span></div><div><MapPin/><span>{t.pickup}<small>{store.pickup_address||t.pickupHint}</small></span></div><div><Gift/><span>{t.tagline}<small>{t.guest}</small></span></div></section>
      <section className="catalog-section" ref={catalogRef}>
        <div className="section-top"><div><h2>{t.collection}</h2><p>{products.some(p=>p.demo_image!==null&&!p.image)&&<>{t.demo} · </>}{visible.length} {t.results.toLowerCase()}</p></div><label className="sort"><SlidersHorizontal size={17}/><select aria-label={t.sort} value={sort} onChange={e=>setSort(e.target.value)}><option value="featured">{t.featured}</option><option value="low">{t.low}</option><option value="high">{t.high}</option></select></label></div>
        <div className="filters">{[['all',t.all],...cats.map(c=>[c.id,local(c.name)]),['deals',t.deals],['favorites',t.favorites]].map(([id,name])=><button key={id} className={category===id?'selected':''} onClick={()=>setCategory(id)}>{name}</button>)}</div>
        {!data&&!failure&&<p className="empty">{t.loading}</p>}
        {failure&&<div className="empty">{t.network}<button className="button secondary" onClick={load}>{t.retry}</button></div>}
        {data&&!visible.length&&<div className="empty"><Flower2 size={40}/><p>{t.empty}</p><button className="button secondary" onClick={()=>browse()}>{t.clear}</button></div>}
        <div className="product-grid">{visible.map(p=><article className="product" key={p.id}>
          <div className="product-image"><button className="image-open" aria-label={local(p.name)} onClick={()=>showProduct(p)}><Photo product={p}/></button>{p.old_price&&<span className="discount">−{Math.round((1-p.price/p.old_price)*100)}%</span>}<button className={'favorite '+(favorites.includes(p.id)?'liked':'')} onClick={()=>toggleFavorite(p.id)} aria-label={t.favorites} aria-pressed={favorites.includes(p.id)}><Heart size={20} fill={favorites.includes(p.id)?'currentColor':'none'}/></button></div>
          <div className="product-copy"><small>{local(cats.find(c=>c.id===p.category)?.name)}</small><button className="product-name" onClick={()=>showProduct(p)}>{local(p.name)}</button><div className="price-row"><div><strong>{money(p.price)}</strong>{p.old_price&&<del>{money(p.old_price)}</del>}</div><button className="add-button" disabled={!p.stock} onClick={()=>add(p)} aria-label={t.add}>{p.stock?<><Plus size={17}/><span>{t.add}</span></>:t.out}</button></div></div>
        </article>)}</div>
      </section>
      <section className="closing"><div><Flower2 size={29}/><h2>{t.tagline}</h2><button className="button secondary" onClick={()=>browse()}>{t.shop}<ChevronRight size={18}/></button></div><Photo product={products.filter(p=>p.image)[2]} index={3}/><Photo product={products.filter(p=>p.image)[3]} index={5}/></section>
    </main>
    <footer><div className="container footer-inner"><div className="footer-brand"><Flower2/><div><b>Grigoryans Flowers</b><p>{t.footer}</p></div></div>{(store.phone||store.email||store.pickup_address)&&<div><b>{t.contact}</b>{store.phone&&<a href={'tel:'+store.phone}>{store.phone}</a>}{store.email&&<a href={'mailto:'+store.email}>{store.email}</a>}{store.pickup_address&&<p>{store.pickup_address}</p>}</div>}<div><b>{t.deliveryInfo}</b><p>{local(store.delivery_area)||t.deliveryNote}</p></div><small>© {new Date().getFullYear()} Grigoryans Flowers</small></div></footer>
    {toast&&<div role="status" className="toast"><CheckCircle2 size={20}/>{toast==='added'?t.add:t[toast]||t.generic}</div>}
    {modal==='product'&&selected&&<Modal title={local(selected.name)} onClose={close} wide><div className="detail"><div><Photo product={detailImage?{image:detailImage}:selected}/>{selected.gallery?.length>0&&<div className="gallery-thumbs">{[selected.image,...selected.gallery].filter(Boolean).map((url,i)=><button key={i} type="button" onClick={()=>setDetailImage(url)} aria-label={t.details+" "+(i+1)}><img src={url} alt=""/></button>)}</div>}</div><div><p>{local(selected.description)}</p><strong className="detail-price">{money(selected.price)}</strong>{selected.old_price&&<del>{money(selected.old_price)}</del>}<button className="button primary" onClick={()=>add(selected)} disabled={!selected.stock}><ShoppingBag size={18}/>{selected.stock?t.add:t.out}</button><button className="button secondary" onClick={()=>toggleFavorite(selected.id)}><Heart size={18} fill={favorites.includes(selected.id)?'currentColor':'none'}/>{t.favorites}</button></div></div></Modal>}
    {modal==='cart'&&<Modal title={t.cart+' ('+count+')'} onClose={close}>{!lines.length?<div className="empty"><ShoppingBag size={40}/><p>{t.cartEmpty}</p><button className="button primary" onClick={close}>{t.continue}</button></div>:<><div className="cart-list">{lines.map(p=><div className="cart-line" key={p.id}><Photo product={p}/><div><b>{local(p.name)}</b><span>{money(p.price)}</span><div className="qty"><button aria-label="Decrease" onClick={()=>change(p.id,-1)}><Minus size={15}/></button><span>{p.qty}</span><button aria-label="Increase" disabled={p.qty>=Math.min(20,p.stock)} onClick={()=>change(p.id,1)}><Plus size={15}/></button></div>{p.qty>p.stock&&<small className="error">{t.out_of_stock}</small>}</div><button className="icon-btn" aria-label={t.remove} onClick={()=>setCart(old=>{let n={...old};delete n[p.id];return n})}><X size={18}/></button></div>)}</div>{renderTotals()}<button className="button primary full" disabled={lines.some(p=>p.qty>p.stock)} onClick={()=>{setRequestId(uuid());open('checkout')}}>{t.checkout}<ArrowRight size={18}/></button><button className="text-button" onClick={close}>{t.continue}</button></>}</Modal>}
    {modal==='checkout'&&<Modal title={t.checkout} onClose={close}><p className="muted">{t.guest}</p><form className="form" onSubmit={checkout}>
      <div className="field-pair"><label>{t.name}<input name="name" required maxLength={160}/></label><label>{t.phone}<input name="phone" type="tel" required minLength={5} maxLength={50}/></label></div><label>{t.email}<input name="email" type="email" required={payment==='card'} defaultValue={user?.email||''}/></label><label>{t.recipient}<input name="recipient" maxLength={160}/></label>
      <fieldset><legend>{t.fulfillment}</legend><div className="choices">{['delivery','pickup'].map(v=><label key={v} className={fulfillment===v?'choice active':'choice'}><input type="radio" name="fulfillmentChoice" checked={fulfillment===v} onChange={()=>setFulfillment(v)}/>{v==='delivery'?<Truck size={18}/>:<MapPin size={18}/>} {t[v]}</label>)}</div></fieldset>
      {fulfillment==='delivery'?<label>{t.address}<input name="address" required maxLength={350}/></label>:<p className="muted">{store.pickup_address||t.pickupHint}</p>}
      <label>{t.note}<textarea name="note" maxLength={800} rows={2}/></label>
      <fieldset><legend>{t.payment}</legend><label className="choice"><input type="radio" checked={payment==='cash'} onChange={()=>setPayment('cash')}/>{t.cash}</label><label className="choice"><input type="radio" checked={payment==='card'} disabled={!store.online_payment_enabled} onChange={()=>setPayment('card')}/>{t.card}</label><small className="muted">{store.online_payment_enabled?t.cardHint:t.cardUnavailable}</small></fieldset>
      {renderTotals(true)}{errorBox}<button className="button primary full" disabled={busy||!lines.length}>{busy?t.sending:t.place}</button></form></Modal>}
    {modal==='auth'&&<Modal title={authMode==='login'?t.login:t.register} onClose={close}><form className="form" onSubmit={authSubmit}><label>{t.username}<input name="username" required autoComplete="username" maxLength={150}/></label>{authMode==='register'&&<label>{t.email}<input name="email" type="email" required/></label>}<label>{t.password}<input name={authMode==='login'?'password':'password1'} type="password" required autoComplete={authMode==='login'?'current-password':'new-password'}/></label>{authMode==='register'&&<label>{t.confirmPassword}<input name="password2" type="password" required autoComplete="new-password"/></label>}{errorBox}<button className="button primary" disabled={busy}>{authMode==='login'?t.login:t.register}</button></form><button className="text-button" onClick={()=>{setAuthMode(authMode==='login'?'register':'login');setError('')}}>{authMode==='login'?t.register:t.login}</button></Modal>}
    {modal==='account'&&<Modal title={t.account} onClose={close}><p>{user?.username} · {user?.email}</p><h3>{t.orders}</h3>{orders.length===0&&<p className="muted">{t.noOrders}</p>}{orders.map(o=><button className="order-list" key={o.token} onClick={()=>refreshOrder(o.token)}><span>{o.reference}<small>{t[o.status]}</small></span><b>{money(o.total)}</b><ChevronRight size={16}/></button>)}{errorBox}<button className="button secondary full" onClick={signout}>{t.logout}</button></Modal>}
    {modal==='order'&&order&&<Modal title={t.order+' '+order.reference} onClose={close}><div className="order-success"><CheckCircle2 size={40}/><h3>{t.success}</h3></div><div className="totals"><div><span>{t.status}</span><b>{t[order.status]}</b></div><div><span>{t.paymentStatus}</span><b>{t[order.payment_state]}</b></div>{order.items.map((item,i)=><div key={i}><span>{item.quantity} × {local(item.name)}</span><b>{money(item.unit_price*item.quantity)}</b></div>)}<div><span>{t.fee}</span><b>{money(order.delivery_fee)}</b></div><div className="total"><span>{t.total}</span><strong>{money(order.total)}</strong></div></div>{order.payment==='card'&&order.payment_state==='unpaid'&&order.status!=='cancelled'&&(order.payment_url?<a className="button primary full" href={order.payment_url} target="_blank" rel="noopener noreferrer">{t.pay}</a>:<p className="muted">{t.cardPending}</p>)}<p className="muted">{t.saveOrder}</p><button className="button secondary full" onClick={copyOrder}>{t.copy}</button><button className="text-button" onClick={()=>refreshOrder(order.token)}><RefreshCw size={15}/>{t.track}</button>{errorBox}</Modal>}
  </>
}
createRoot(document.getElementById('root')).render(<App/>);
