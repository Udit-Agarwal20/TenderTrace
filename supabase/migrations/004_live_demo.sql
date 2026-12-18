-- No document storage. Only derived results from the fixed, server-owned example.
create table if not exists trace.demo_events (
  id uuid primary key default gen_random_uuid(),
  actor uuid not null,
  started timestamptz not null default now(),
  signature text not null,
  state text not null check(state in ('hit','running','done','failed','quota')),
  result jsonb
);
create index if not exists demo_recent on trace.demo_events(started);
alter table trace.demo_events enable row level security;
revoke all on trace.demo_events from public, trace_api;

-- Serialize admission across instances. The lease outlasts both SDK timeouts.
create or replace function trace.begin_demo(sig text, daily integer)
returns jsonb language plpgsql security definer set search_path=pg_catalog as $$
declare
  uid uuid := current_setting('trace.owner',true)::uuid;
  at_time timestamptz;
  midnight timestamptz;
  cached trace.demo_events%rowtype;
  ticket uuid;
begin
  perform pg_advisory_xact_lock(740612, -1);
  at_time := clock_timestamp();
  midnight := date_trunc('day',at_time,'America/Los_Angeles');
  delete from trace.demo_events where started < at_time - interval '3 days';
  if (select count(*) from trace.demo_events where started > at_time-interval '1 minute') >= 60
     or (select count(*) from trace.demo_events where actor=uid and started > at_time-interval '1 minute') >= 6
  then return '{"mode":"limited"}'; end if;
  select * into cached from trace.demo_events where signature=sig and state='done'
    and started > at_time-interval '24 hours' order by started desc limit 1;
  if found then
    insert into trace.demo_events(actor,signature,state) values(uid,sig,'hit');
    return jsonb_build_object('mode','cached','result',cached.result);
  end if;
  if exists(select from trace.demo_events where state='running' and started > at_time-interval '3 minutes')
  then return '{"mode":"busy"}'; end if;
  if daily < 1 or exists(select from trace.demo_events where state <> 'hit' and
       (started > at_time-interval '5 minutes' or
       (started >= midnight and (actor=uid or state='quota'))))
     or (select count(*) from trace.demo_events where started>=midnight and state <> 'hit') >= least(daily,2)
  then return '{"mode":"limited"}'; end if;
  insert into trace.demo_events(actor,signature,state,started) values(uid,sig,'running',at_time) returning id into ticket;
  return jsonb_build_object('mode','live','ticket',ticket);
end $$;

create or replace function trace.finish_demo(ticket uuid, outcome text, payload jsonb)
returns boolean language plpgsql security definer set search_path=pg_catalog as $$
begin
  update trace.demo_events set state=outcome,result=payload
    where actor=current_setting('trace.owner',true)::uuid and id=ticket and state='running'
    and started > clock_timestamp()-interval '3 minutes'
    and outcome in ('done','failed','quota') and ((outcome='done')=(payload is not null));
  return found;
end $$;
revoke all on function trace.begin_demo(text,integer), trace.finish_demo(uuid,text,jsonb) from public;
grant execute on function trace.begin_demo(text,integer), trace.finish_demo(uuid,text,jsonb) to trace_api;
