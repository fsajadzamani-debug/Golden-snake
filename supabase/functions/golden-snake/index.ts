const HOME="https://fsajadzamani-debug.github.io/Golden-snake/";
const CORS={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Headers":"authorization, x-client-info, apikey, content-type","Access-Control-Allow-Methods":"GET,POST,OPTIONS"};
function respond(data:unknown,status=200){return new Response(JSON.stringify(data),{status,headers:{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store",...CORS}})}
function errorText(e:unknown){return e instanceof Error?e.message:"خطای ناشناخته"}
Deno.serve(async(req:Request)=>{
 if(req.method==="OPTIONS")return new Response(null,{status:204,headers:CORS});
 if(req.method==="GET")return Response.redirect(HOME,302);
 if(req.method!=="POST")return respond({error:"درخواست مجاز نیست"},405);
 let b:Record<string,unknown>;
 try{b=await req.json()}catch{return respond({error:"داده نامعتبر است"},400)}
 const action=String(b.action??"");
 const url=Deno.env.get("SUPABASE_URL"),key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
 if(!url||!key)return respond({error:"تنظیمات سرور در دسترس نیست"},503);
 async function db(path:string,method="GET",body?:unknown,prefer?:string):Promise<any>{
  const r=await fetch(url+"/rest/v1/"+path,{method,headers:{"apikey":key!,"Authorization":"Bearer "+key!,"Content-Type":"application/json",...(prefer?{"Prefer":prefer}:{})},...(body===undefined?{}:{body:JSON.stringify(body)})});
  const raw=await r.text();let data:any;try{data=raw?JSON.parse(raw):null}catch{data={message:"پاسخ سرور قابل خواندن نیست"}}
  if(!r.ok)throw new Error((typeof data?.message==="string"?data.message:"خطای پایگاه داده").slice(0,200));
  return data;
 }
 async function isOwner(pw:string){if(pw.length<10||pw.length>100)return false;return (await db("rpc/gs_owner_verify","POST",{p_password:pw}))===true}
 try{
  if(action.startsWith("admin_")){
   const password=String(b.password??"");
   if(!(await isOwner(password)))return respond({error:"رمز مدیریت اشتباه است"},403);
   if(action==="admin_check")return respond({ok:true});
   if(action==="admin_list"){
    const rows=await db("gs_house_tasks?select=house,task_text&order=house.asc");
    return respond({tasks:rows});
   }
   if(action==="admin_get"){
    const house=Number(b.house);
    if(!Number.isInteger(house)||house<1||house>100)return respond({error:"شماره خانه نامعتبر است"},400);
    const rows=await db("gs_house_tasks?house=eq."+house+"&select=house,task_text,image_data");
    return respond({task:rows[0]??{house,task_text:"",image_data:null}});
   }
   if(action==="admin_save"){
    const house=Number(b.house),task=b.task_text,image=b.image_data;
    if(!Number.isInteger(house)||house<1||house>100||typeof task!=="string"||task.length>1500)return respond({error:"شماره خانه یا متن نامعتبر است"},400);
    if(image!==null&&image!==undefined&&(typeof image!=="string"||image.length>230000||!/^data:image\/(?:jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(image)))return respond({error:"حجم یا فرمت تصویر قابل قبول نیست"},400);
    await db("gs_house_tasks?on_conflict=house","POST",{house,task_text:task,image_data:image??null,updated_at:new Date().toISOString()},"resolution=merge-duplicates,return=minimal");
    return respond({ok:true,house});
   }
   if(action==="admin_change"){
    const next=String(b.new_password??"");
    if(next.length<10||next.length>80)return respond({error:"رمز جدید باید ۱۰ تا ۸۰ کاراکتر باشد"},400);
    const success=await db("rpc/gs_owner_change","POST",{p_old:password,p_new:next});
    return respond({ok:success===true});
   }
   return respond({error:"عملیات مدیریت ناشناخته است"},400);
  }
  const code=String(b.code??"").toUpperCase(),token=String(b.token??"");
  if(!/^[A-Z0-9]{8}$/.test(code)||! /^[a-f0-9]{64}$/.test(token))return respond({error:"کد اتاق یا کلید معتبر نیست"},400);
  if(action==="task_get"){
    const house=Number(b.house);
    if(!Number.isInteger(house)||house<1||house>100)return respond({error:"شماره خانه نامعتبر است"},400);
    await db("rpc/gs_action","POST",{p_action:"state",p_code:code,p_token:token,p_name:null});
    const rows=await db("gs_house_tasks?house=eq."+house+"&select=house,task_text,image_data");
    return respond({task:rows[0]??{house,task_text:"",image_data:null}});
  }
  if(!["create","join","state","roll","reset"].includes(action))return respond({error:"درخواست نامعتبر است"},400);
  const name=typeof b.name==="string"?b.name:null;
  const data=await db("rpc/gs_action","POST",{p_action:action,p_code:code,p_token:token,p_name:name});
  return respond(data);
 }catch(e){return respond({error:errorText(e)},400)}
});
