-- Exclusively accessed via the API after ownership verification. No browser grants.
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values('tendertrace','tendertrace',false,26214400,array['application/pdf'])
on conflict(id) do update set public=false;
alter table trace.workspaces add constraint auth_owner foreign key(owner) references auth.users(id) on delete cascade not valid;
