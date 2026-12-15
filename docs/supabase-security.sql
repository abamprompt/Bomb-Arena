-- =====================================================================================
-- BOMB ARENA: Supabase security setup
-- Run this once in the Supabase dashboard: SQL Editor -> New query -> paste -> Run.
-- Needed before online play works with the current index.html.
-- =====================================================================================

-- 1. Public key column -----------------------------------------------------------------
-- Each player stores the public key their game uses to sign multiplayer messages.
alter table public.ba_room_players add column if not exists pubkey text;

-- 2. Players may only write their OWN membership row ----------------------------------
-- Signed messages are only safe if nobody can overwrite another player's pubkey.
-- If ba_room_players already has insert/update/delete policies, check that each one
-- requires player_id = auth.uid(). If it has none, these create them.
alter table public.ba_room_players enable row level security;

drop policy if exists "ba members insert own row" on public.ba_room_players;
create policy "ba members insert own row" on public.ba_room_players
  for insert to authenticated with check (player_id = auth.uid());

drop policy if exists "ba members update own row" on public.ba_room_players;
create policy "ba members update own row" on public.ba_room_players
  for update to authenticated using (player_id = auth.uid()) with check (player_id = auth.uid());

drop policy if exists "ba members delete own row" on public.ba_room_players;
create policy "ba members delete own row" on public.ba_room_players
  for delete to authenticated using (player_id = auth.uid());

-- Players need to read the rows of rooms (to count members and read public keys).
drop policy if exists "ba members read" on public.ba_room_players;
create policy "ba members read" on public.ba_room_players
  for select to authenticated using (true);

-- 3. Private room channels (Realtime Authorization) ------------------------------------
-- Only members of a room may receive or send on its channel "ba-room-<room id>".
drop policy if exists "ba room members receive" on realtime.messages;
create policy "ba room members receive" on realtime.messages
  for select to authenticated
  using (
    realtime.topic() like 'ba-room-%'
    and exists (
      select 1 from public.ba_room_players rp
      where rp.room_id::text = substr(realtime.topic(), 9)
        and rp.player_id = auth.uid()
    )
  );

drop policy if exists "ba room members send" on realtime.messages;
create policy "ba room members send" on realtime.messages
  for insert to authenticated
  with check (
    realtime.topic() like 'ba-room-%'
    and exists (
      select 1 from public.ba_room_players rp
      where rp.room_id::text = substr(realtime.topic(), 9)
        and rp.player_id = auth.uid()
    )
  );

-- Then in the dashboard: Realtime -> Settings -> turn OFF "Allow public access",
-- so channels can only be used as private channels.

-- 4. Close ghost rooms (optional but recommended) -------------------------------------
-- The game already cleans up when a tab is closed, but a phone that dies or loses signal
-- cannot. This closes waiting rooms older than 30 minutes and removes their members.
create or replace function public.ba_close_stale_rooms()
returns void
language sql
security definer
set search_path = public
as $$
  delete from public.ba_room_players rp
  using public.ba_rooms r
  where rp.room_id = r.id
    and r.status in ('waiting', 'closed')
    and r.created_at < now() - interval '30 minutes';

  update public.ba_rooms
  set status = 'closed'
  where status = 'waiting'
    and created_at < now() - interval '30 minutes';
$$;

revoke all on function public.ba_close_stale_rooms() from public, anon, authenticated;

-- Run it every 10 minutes (needs the pg_cron extension: Database -> Extensions -> pg_cron):
-- select cron.schedule('ba-close-stale-rooms', '*/10 * * * *', 'select public.ba_close_stale_rooms()');
