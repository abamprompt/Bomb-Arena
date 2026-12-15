-- =====================================================================================
-- BOMB ARENA: make the database match the game (run once, after supabase-security.sql)
-- Supabase dashboard -> SQL Editor -> New query -> paste everything -> Run.
-- Safe to run again: every step checks what already exists.
-- =====================================================================================

-- 1. Columns the game uses ------------------------------------------------------------
alter table public.ba_room_players add column if not exists robot text;
alter table public.ba_room_players add column if not exists is_ready boolean not null default false;
alter table public.ba_player_stats add column if not exists ranking_points integer not null default 0;
alter table public.ba_player_stats add column if not exists favorite_robot text;

-- 2. Keep ba_rooms.updated_at current on every change ---------------------------------
create or replace function public.ba_touch_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists ba_rooms_touch on public.ba_rooms;
create trigger ba_rooms_touch before update on public.ba_rooms
  for each row execute function public.ba_touch_updated_at();

-- 3. Who may read and write what ------------------------------------------------------
-- Table privileges first (without these: "permission denied for table ..."). RLS below then
-- limits which rows each player can touch.
grant usage on schema public to anon, authenticated;
grant select, insert, update on public.ba_rooms to authenticated;
grant select, insert, update, delete on public.ba_room_players to authenticated;
grant select on public.ba_players to anon, authenticated;
grant select on public.ba_player_stats to anon, authenticated;

alter table public.ba_rooms enable row level security;

drop policy if exists "ba rooms read" on public.ba_rooms;
create policy "ba rooms read" on public.ba_rooms
  for select to authenticated using (true);

drop policy if exists "ba rooms host creates" on public.ba_rooms;
create policy "ba rooms host creates" on public.ba_rooms
  for insert to authenticated with check (host_player_id = auth.uid());

drop policy if exists "ba rooms host updates" on public.ba_rooms;
create policy "ba rooms host updates" on public.ba_rooms
  for update to authenticated using (host_player_id = auth.uid()) with check (host_player_id = auth.uid());

-- Leaderboard: everyone (also signed-out visitors) may read names and stats.
alter table public.ba_players enable row level security;
drop policy if exists "ba players read" on public.ba_players;
create policy "ba players read" on public.ba_players
  for select to anon, authenticated using (true);

alter table public.ba_player_stats enable row level security;
drop policy if exists "ba stats read" on public.ba_player_stats;
create policy "ba stats read" on public.ba_player_stats
  for select to anon, authenticated using (true);
-- Stats are only written by ba_submit_match_result below (no insert/update policy on purpose).

-- 4. Save a finished match (called by the room host) ---------------------------------
create or replace function public.ba_submit_match_result(
  p_room_id uuid,
  p_winner_id uuid,
  p_duration_seconds integer,
  p_difficulty text,
  p_players jsonb
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  v_room   public.ba_rooms%rowtype;
  v_id     uuid;
  v_count  integer;
  v_p      jsonb;
  v_pid    uuid;
  v_place  integer;
  v_points integer;
  v_robot  text;
begin
  select * into v_room from public.ba_rooms where id = p_room_id for update;
  if not found then raise exception 'Room not found.'; end if;
  if v_room.host_player_id is distinct from auth.uid() then raise exception 'Only the room host can save results.'; end if;
  if v_room.status <> 'playing' then raise exception 'This match is not in progress (already saved?).'; end if;
  if p_difficulty not in ('easy', 'medium', 'hard') then raise exception 'Unknown difficulty.'; end if;
  if jsonb_typeof(p_players) <> 'array' then raise exception 'Bad player list.'; end if;

  v_count := jsonb_array_length(p_players);
  if v_count < 2 or v_count > 4 then raise exception 'A match has 2 to 4 players.'; end if;
  if (select count(distinct e->>'player_id') from jsonb_array_elements(p_players) e) <> v_count then
    raise exception 'A player is listed twice.';
  end if;
  if exists (
    select 1 from jsonb_array_elements(p_players) e
    where not exists (
      select 1 from public.ba_room_players rp
      where rp.room_id = p_room_id and rp.player_id = (e->>'player_id')::uuid
    )
  ) then
    raise exception 'Every player must be a member of the room.';
  end if;
  if p_winner_id is not null and not exists (
    select 1 from jsonb_array_elements(p_players) e where (e->>'player_id')::uuid = p_winner_id
  ) then
    raise exception 'The winner did not play in this match.';
  end if;

  insert into public.ba_match_results (room_id, winner_player_id, difficulty, started_at, ended_at)
  values (
    p_room_id, p_winner_id, p_difficulty,
    now() - make_interval(secs => greatest(0, least(coalesce(p_duration_seconds, 0), 3600))),
    now()
  )
  returning id into v_id;

  for v_p in select value from jsonb_array_elements(p_players) loop
    v_pid    := (v_p->>'player_id')::uuid;
    v_place  := greatest(1, least(4, coalesce((v_p->>'placement')::integer, 4)));
    -- Ranking points: 1st 30, 2nd 15, 3rd 8, 4th 3, plus 2 per knock-out (at most 3).
    v_points := (case v_place when 1 then 30 when 2 then 15 when 3 then 8 else 3 end)
                + 2 * greatest(0, least(coalesce((v_p->>'kills')::integer, 0), 3));
    v_robot  := case when v_p->>'robot' in ('blue', 'purple', 'orange', 'green') then v_p->>'robot' end;

    insert into public.ba_player_stats as s
      (player_id, matches_played, wins, losses, ranking_points, favorite_robot, updated_at)
    values (
      v_pid, 1,
      case when v_pid = p_winner_id then 1 else 0 end,
      case when p_winner_id is not null and v_pid <> p_winner_id then 1 else 0 end,
      v_points, v_robot, now()
    )
    on conflict (player_id) do update set
      matches_played = s.matches_played + 1,
      wins           = s.wins + excluded.wins,
      losses         = s.losses + excluded.losses,
      ranking_points = s.ranking_points + excluded.ranking_points,
      favorite_robot = coalesce(excluded.favorite_robot, s.favorite_robot),
      updated_at     = now();
  end loop;

  -- Back to the lobby so the same room can play a rematch.
  update public.ba_rooms set status = 'waiting' where id = p_room_id;
  return v_id;
end $$;

revoke all on function public.ba_submit_match_result(uuid, uuid, integer, text, jsonb) from public, anon;
grant execute on function public.ba_submit_match_result(uuid, uuid, integer, text, jsonb) to authenticated;

-- 5. Ghost rooms: corrected (the database allows 'cancelled', not 'closed') ------------
create or replace function public.ba_close_stale_rooms()
returns void
language sql
security definer
set search_path = public
as $$
  update public.ba_rooms
  set status = 'cancelled'
  where status in ('waiting', 'playing')
    and updated_at < now() - interval '30 minutes';

  delete from public.ba_room_players rp
  using public.ba_rooms r
  where rp.room_id = r.id
    and r.status in ('cancelled', 'finished');
$$;

revoke all on function public.ba_close_stale_rooms() from public, anon, authenticated;

-- Optional, every 10 minutes (needs pg_cron: Database -> Extensions -> pg_cron):
-- select cron.schedule('ba-close-stale-rooms', '*/10 * * * *', 'select public.ba_close_stale_rooms()');
