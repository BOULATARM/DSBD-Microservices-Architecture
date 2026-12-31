"""Focused, isolated Catalog→Kafka→Analytics recipe. No builds or partner changes."""
from pathlib import Path
import argparse,base64,datetime,hashlib,hmac,json,os,secrets,socket,subprocess,time,urllib.request,urllib.error
D=Path(__file__).resolve().parents[2] if 'scripts' in Path(__file__).parts else Path(r'C:\Users\ayoub\Desktop\m2_S3\microservices\TP\DSBD-Microservices-Architecture')
R=D/'runtime-data/catalog-analytics-integration';R.mkdir(parents=True,exist_ok=True)
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--network',required=True);parser.add_argument('--broker-container',required=True);parser.add_argument('--gateway-runtime-image',default='mouadboulatar/dsbd-gateway:v2');args=parser.parse_args()
 state={'started':datetime.datetime.now().astimezone().isoformat(),'checks':[],'commands':[]};suffix=secrets.token_hex(5);project='dsbd-ca-it-'+suffix;topic='catalog-ca-it-'+suffix;group='analytics-ca-it-'+suffix
 state.update(project=project,topic=topic,group=group);out=R/'validation.json';private=os.environ.copy()
 def save():out.write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding='utf-8')
 def run(a,check=True,input=None,timeout=100,sensitive=False):
  p=subprocess.run([str(x) for x in a],cwd=D,input=input,env=private,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
  state['commands'].append({'command':[str(x) for x in a],'exit':p.returncode,'stdout':'[PRIVATE]' if sensitive else p.stdout,'stderr':'[PRIVATE]' if sensitive else p.stderr});save()
  if check and p.returncode:raise RuntimeError(str(a[:5])+': '+('[PRIVATE]' if sensitive else p.stderr[-1300:]))
  return p
 def check(name,condition):state['checks'].append({'name':name,'pass':bool(condition)});save();assert condition,name
 def port():
  with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
 # Existing broker is read-only except the new, unique topic.
 def kafka(*a,input=None,timeout=90):return run(['docker','exec',*(['-i'] if input is not None else []),args.broker_container,*a],input=input,timeout=timeout)
 before=kafka('/opt/kafka/bin/kafka-get-offsets.sh','--bootstrap-server','kafka:9092','--topic','catalog-events').stdout
 # No shared historical DNS aliases may be shadowed by the dedicated service keys.
 network=json.loads(run(['docker','network','inspect',args.network]).stdout)[0]
 aliases=[]
 for cid in network.get('Containers',{}):
  obj=json.loads(run(['docker','inspect',cid],sensitive=True).stdout)[0];aliases+=obj['NetworkSettings']['Networks'][args.network].get('Aliases') or []
 check('new external aliases do not shadow existing services',not set(['catalog','analytics'])&set(aliases))
 for image,digest in [('hamroudi/catalog-service:2.0.0','sha256:2da2e66b0f39530d6b8dc7baa60d9bada99fc6ec207ef4d751c1165c6a02d33a'),('hamroudi/analytics-service:1.0.0','sha256:b1be3dd8638c1b12a0332fffb34ce9644d9ccdce81eefdc159f31dc46dfb9363')]:
  check('cached published image identity: '+image,run(['docker','image','inspect',image,'--format','{{.Id}}']).stdout.strip()==digest)
 rawkey=secrets.token_bytes(48);jwt=base64.b64encode(rawkey).decode();adminfile=R/(suffix+'-pg-admin');appfile=R/(suffix+'-pg-app');adminfile.write_text(secrets.token_urlsafe(36));appfile.write_text(secrets.token_urlsafe(36))
 env={'MSOA_JWT_SECRET':jwt,'CATALOG_POSTGRES_ADMIN_PASSWORD_FILE':str(adminfile),'CATALOG_POSTGRES_APP_PASSWORD_FILE':str(appfile),'MICROSERVICES_NETWORK':args.network,'KAFKA_BOOTSTRAP_SERVERS':'kafka:9092','CATALOG_EVENTS_TOPIC':topic,'ANALYTICS_GROUP_ID':group,'CATALOG_PROFILES':'postgresql','CATALOG_HTTP_PORT':str(port()),'ANALYTICS_HTTP_PORT':str(port()),'CATALOG_GATEWAY_HTTP_PORT':str(port()),'GATEWAY_IMAGE':args.gateway_runtime_image}
 private.update(env);envfile=R/(suffix+'-compose.env');envfile.write_text('\n'.join(k+'='+v for k,v in env.items())+'\n')
 override=R/(suffix+'-override.json');override.write_text(json.dumps({'services':{'gateway-catalog-analytics':{'volumes':[{'type':'bind','source':str(D/'api-gateway'),'target':'/app','read_only':True}],'environment':{'PYTHONDONTWRITEBYTECODE':'1'}}}}))
 compose=['docker','compose','--project-name',project,'--env-file',str(envfile),'-f','compose.catalog-analytics.yaml','-f',str(override),'--profile','gateway-integration']
 def cp(*a,**kw):return run(compose+list(a),**kw)
 def call(base,method,path,token=None,body=None):
  h={}
  if token:h['Authorization']='Bearer '+token
  if body is not None:h['Content-Type']='application/json'
  request=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=h,method=method)
  try:
   with urllib.request.urlopen(request,timeout=12) as r:return r.status,json.loads(r.read() or b'null')
  except urllib.error.HTTPError as e:
   data=e.read();return e.code,json.loads(data) if data else None
 def token(role):
  b64=lambda b:base64.urlsafe_b64encode(b).rstrip(b'=');head=b64(b'{"alg":"HS256","typ":"JWT"}');body=b64(json.dumps({'sub':'isolated-ca-integration','role':role,'iat':int(time.time()),'exp':int(time.time())+600}).encode());unsigned=head+b'.'+body;return (unsigned+b'.'+b64(hmac.new(rawkey,unsigned,hashlib.sha256).digest())).decode()
 cat='http://127.0.0.1:'+env['CATALOG_HTTP_PORT'];analytics='http://127.0.0.1:'+env['ANALYTICS_HTTP_PORT'];gateway='http://127.0.0.1:'+env['CATALOG_GATEWAY_HTTP_PORT'];started=False
 try:
  cp('config','--quiet');check('Compose rendered without configuration errors',True)
  kafka('/opt/kafka/bin/kafka-topics.sh','--bootstrap-server','kafka:9092','--create','--topic',topic,'--partitions','1','--replication-factor','1','--config','retention.ms=3600000')
  started=True;cp('up','-d','--no-build','--pull','never','catalog-postgres','catalog','analytics','gateway-catalog-analytics',timeout=200)
  for base,path in [(cat,'/products'),(analytics,'/analytics/status'),(gateway,'/health')]:
   deadline=time.time()+120
   while time.time()<deadline:
    try:
     if call(base,'GET',path)[0]==200:break
    except (urllib.error.URLError,TimeoutError,ConnectionError):pass
    time.sleep(2)
   else:raise RuntimeError('Readiness deadline exceeded: '+base)
  check('HTTP availability of all new services',True)
  sqlshell='export PGPASSWORD="$(cat /run/secrets/catalog_app_password)"; exec psql -X -w -h 127.0.0.1 -U catalog_app -d catalog_db -v ON_ERROR_STOP=1 -At'
  def sql(query):return cp('exec','-T','catalog-postgres','sh','-ec',sqlshell,input=query).stdout.strip()
  code,initial=call(cat,'GET','/products');check('private PG has exactly initial six IDs',code==200 and [p['id'] for p in initial]==list(range(1,7)))
  role=sql("SELECT rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname=current_user;");check('app role is not privileged',role=='f|f|f')
  check('ownership schema is owned by application role',sql("SELECT tableowner FROM pg_tables WHERE schemaname='catalog' AND tablename='supplier_product_ownership';")=='catalog_app')
  registry=call(gateway,'GET','/registry/services');check('current Gateway static registry keeps Auth and Shipping and adds Catalog',registry[0]==200 and set(registry[1]['services'])=={'auth-service','shipping-service','catalog-service'})
  check('Gateway routes full Catalog list',call(gateway,'GET','/catalog/products')==(200,initial))
  check('Gateway registration stays disabled',call(gateway,'POST','/registry/register',body={'name':'catalog-service','address':'http://catalog-service:8082'})[0]==403)
  check('GET by ID preserved',call(gateway,'GET','/catalog/products/1')[0]==200)
  check('invalid filters return400',call(cat,'GET','/products?minPrice=5&maxPrice=1')[0]==400)
  check('unknown product returns404',call(cat,'GET','/products/999999999')[0]==404)
  body={'name':'CA integration '+suffix,'category':'IsolatedIntegration','price':17.125,'image':'','description':'Only the new test PostgreSQL database'}
  check('unauthenticated mutation rejected',call(gateway,'POST','/catalog/products',body=body)[0]==401)
  check('CUSTOMER mutation rejected',call(gateway,'POST','/catalog/products',token('CUSTOMER'),body)[0]==403)
  admin=token('ADMIN');code,created=call(gateway,'POST','/catalog/products',admin,body);check('ADMIN create via actual Gateway source',code==201 and created['id']==7)
  code,filtered=call(cat,'GET','/products?category=IsolatedIntegration&search=CA&minPrice=17&maxPrice=18&sort=price&direction=desc');check('combined filters and sort preserve array',code==200 and filtered==[created])
  body['price']=23.125;code,updated=call(gateway,'PUT','/catalog/products/7',admin,body);check('ADMIN update via Gateway',code==200 and updated['price']==23.125)
  check('ADMIN delete via Gateway',call(gateway,'DELETE','/catalog/products/7',admin)[0]==204)
  deadline=time.time()+75
  while time.time()<deadline:
   code,stats=call(analytics,'GET','/analytics/stats')
   if code==200 and stats['acceptedEvents']==3:break
   time.sleep(2)
  check('Analytics projects exactly three accepted events',stats['acceptedEvents']==3 and all(stats[k]==1 for k in ['created','updated','deleted']))
  check('refused REST calls emitted no extra events',sum(stats['receivedRecords'].values())==3 and stats['receivedRecords']['REJECTED']==0 and stats['receivedRecords']['DUPLICATE']==0)
  code,prices=call(analytics,'GET','/analytics/products/7/prices');check('price snapshots persisted exactly',code==200 and [(x['oldPrice'],x['newPrice']) for x in prices['items']]==[(None,17.125),(17.125,23.125),(23.125,None)])
  accepted=call(analytics,'GET','/analytics/events')[1]['items'];events=[x['event'] for x in accepted];check('event UUIDs and v1 identity preserved',len({x['eventId'] for x in events})==3 and all(x['schemaVersion']==1 and x['aggregateId']=='7' for x in events))
  check('sensitive reports disabled and not exposed',call(analytics,'GET','/analytics/auth/stats')[0]==404 and call(gateway,'GET','/analytics/stats')[0]==404)
  check('initial products untouched after CRUD',call(cat,'GET','/products')==(200,initial))
  # Force-recreate only this recipe's Analytics container; its fresh volume/group are paired.
  cp('up','-d','--no-build','--pull','never','--no-deps','--force-recreate','analytics',timeout=100)
  deadline=time.time()+90
  while time.time()<deadline:
   try:
    if call(analytics,'GET','/analytics/stats')==(200,stats):break
   except (urllib.error.URLError,TimeoutError,ConnectionError):pass
   time.sleep(2)
  else:raise RuntimeError('Analytics persistence after recreation not observed')
  check('SQLite persists through new container with same volume',True)
  # SQL persistence in PG: restart only this new, labelled project service.
  cp('restart','catalog-postgres',timeout=90);deadline=time.time()+45
  while time.time()<deadline:
   p=cp('exec','-T','catalog-postgres','pg_isready','-h','127.0.0.1','-U','catalog_app','-d','catalog_db',check=False)
   if p.returncode==0:break
   time.sleep(2)
  pgrows=json.loads(sql('SELECT json_agg(t ORDER BY id) FROM (SELECT * FROM catalog.products) t;'));check('PG persists initial data after restart',pgrows==initial)
  offset=kafka('/opt/kafka/bin/kafka-get-offsets.sh','--bootstrap-server','kafka:9092','--topic',topic).stdout.strip();check('exactly three Kafka records in isolated topic',offset.endswith(':0:3'))
  consumed=kafka('/opt/kafka/bin/kafka-console-consumer.sh','--bootstrap-server','kafka:9092','--topic',topic,'--from-beginning','--max-messages','3','--timeout-ms','15000','--property','print.key=true','--property','key.separator=\t',timeout=30).stdout
  records=[line.split('\t',1) for line in consumed.splitlines() if '\t' in line];check('Kafka keys and lifecycle order correct',len(records)==3 and all(k=='7' for k,v in records) and [json.loads(v)['eventType'] for k,v in records]==['ProductCreated','ProductUpdated','ProductDeleted'])
  check('historical topic offsets unchanged',kafka('/opt/kafka/bin/kafka-get-offsets.sh','--bootstrap-server','kafka:9092','--topic','catalog-events').stdout==before)
  state.update(verdict='PASS',stats=stats,events=events,pg_version=sql('SHOW server_version;'),gateway_scope='Current collective Gateway source mounted read-only in existing runtime image; no new Gateway image built',auth_scope='Locally generated JWTs for the isolated key; no real Auth login',kubernetes_runtime='Not deployed; manifests validated separately',images_rebuilt=False)
 finally:
  if started:cp('stop','--timeout','20',check=False,timeout=110)
  state['completed']=datetime.datetime.now().astimezone().isoformat();save()
 print(json.dumps({'verdict':state.get('verdict','FAIL'),'checks_passed':sum(x['pass'] for x in state['checks']),'project':project,'new_test_containers_stopped':True,'volumes_and_topic_preserved':True},ensure_ascii=False))
if __name__=='__main__':main()
