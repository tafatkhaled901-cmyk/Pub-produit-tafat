-- Ne rembourse un job en échec que si un crédit a réellement été débité pour lui.
create or replace function public.refund_video_job(p_job uuid)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
  v_user uuid;
begin
  select user_id into v_user from public.video_jobs where id = p_job for update;
  if v_user is null then
    return;
  end if;
  if not exists (select 1 from public.credit_ledger where job_id = p_job and reason = 'video') then
    return;
  end if;
  if exists (select 1 from public.credit_ledger where job_id = p_job and reason = 'refund') then
    return;
  end if;
  update public.profiles set credits = credits + 1 where id = v_user;
  insert into public.credit_ledger (user_id, job_id, delta, reason)
    values (v_user, p_job, 1, 'refund');
end;
$$;
