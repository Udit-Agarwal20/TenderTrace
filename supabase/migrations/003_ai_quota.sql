-- One UTC counter per workspace. No prompts, keys or document data.
create table if not exists trace.ai_usage (
  owner uuid references trace.workspaces(owner) on delete cascade,
  day date not null,
  attempts integer not null check(attempts > 0),
  reserved_tokens bigint not null check(reserved_tokens > 0),
  primary key(owner,day)
);
create index if not exists ai_usage_day on trace.ai_usage(day);
alter table trace.ai_usage enable row level security;
revoke all on trace.ai_usage from public,trace_api;
grant select on trace.ai_usage to trace_api;
drop policy if exists owned on trace.ai_usage;
create policy owned on trace.ai_usage for select to trace_api
  using(owner=current_setting('trace.owner',true)::uuid);

-- Only the server's trace_api role can call this fixed, parameterized function.
-- Serialize service-wide admission, then commit before any network attempt.
create or replace function trace.reserve_ai(
  allowance bigint, max_attempts integer, owner_cap bigint, service_cap bigint
) returns boolean language plpgsql security definer set search_path=pg_catalog as $$
declare
  uid uuid := current_setting('trace.owner',true)::uuid;
  today date := (statement_timestamp() at time zone 'UTC')::date;
begin
  if allowance <= 0 or allowance > owner_cap or max_attempts < 1 then return false; end if;
  perform pg_advisory_xact_lock(740612, today - date '2000-01-01');
  if not exists(select from trace.workspaces where owner=uid and ai) then return false; end if;
  if (select coalesce(sum(reserved_tokens),0) from trace.ai_usage where day=today)
      + allowance > service_cap then return false; end if;
  insert into trace.ai_usage as usage(owner,day,attempts,reserved_tokens)
    values(uid,today,1,allowance)
    on conflict(owner,day) do update
      set attempts=usage.attempts+1, reserved_tokens=usage.reserved_tokens+allowance
      where usage.attempts < max_attempts and usage.reserved_tokens+allowance <= owner_cap;
  return found;
end $$;
revoke all on function trace.reserve_ai(bigint,integer,bigint,bigint) from public;
grant execute on function trace.reserve_ai(bigint,integer,bigint,bigint) to trace_api;
