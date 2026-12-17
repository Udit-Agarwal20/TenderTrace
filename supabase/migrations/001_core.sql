create schema if not exists trace;
do $$ begin
 if not exists(select 1 from pg_roles where rolname='trace_api') then create role trace_api nologin; end if;
end $$;
grant trace_api to current_user;
grant usage on schema trace to trace_api;
create table if not exists trace.workspaces(
 owner uuid primary key, company text not null default '', category text not null default '', ai boolean not null default false, created timestamptz default now());
create table if not exists trace.projects(
 owner uuid references trace.workspaces on delete cascade, id uuid default gen_random_uuid(), name text not null,
 archived boolean default false, created timestamptz default now(), primary key(owner,id));
create table if not exists trace.documents(
 owner uuid references trace.workspaces on delete cascade, id uuid default gen_random_uuid(), project uuid, name text not null,
 digest text not null, pages jsonb not null, fields jsonb, engine text, created timestamptz default now(),
 primary key(owner,id), foreign key(owner,project) references trace.projects on delete cascade);
create unique index if not exists no_duplicates on trace.documents(owner,coalesce(project,'00000000-0000-0000-0000-000000000000'),digest);
create table if not exists trace.runs(
 owner uuid, id uuid default gen_random_uuid(), project uuid not null, document uuid not null,
 phase text not null, engine text not null, results jsonb, changes jsonb, previous uuid, created timestamptz default now(), updated timestamptz default now(),
 primary key(owner,id), foreign key(owner,project) references trace.projects on delete cascade,
 foreign key(owner,document) references trace.documents on delete cascade);
create index if not exists history on trace.runs(owner,project,created desc);
do $$ declare t text; begin
foreach t in array array['workspaces','projects','documents','runs'] loop
 execute format('alter table trace.%I enable row level security',t);
 execute format('drop policy if exists owned on trace.%I',t);
 execute format('create policy owned on trace.%I for all to trace_api using (owner = current_setting(''trace.owner'',true)::uuid) with check (owner = current_setting(''trace.owner'',true)::uuid)',t);
 execute format('grant select,insert,update,delete on trace.%I to trace_api',t);
end loop;
end $$;
