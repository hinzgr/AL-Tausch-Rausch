
-- Tausch-Rausch: Datenbank für anonyme Nutzer

create table if not exists public.profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    display_name text not null default 'Gast'
);

create table if not exists public.ads (
    id uuid primary key default gen_random_uuid(),
    title text not null,
    category text not null,
    size text,
    condition text,
    price numeric default 0,
    description text,
    image_url text,
    image_path text,
    owner_id uuid not null references auth.users(id) on delete cascade,
    owner_name text,
    created_at timestamptz not null default now()
);

create table if not exists public.favorites (
    user_id uuid not null references auth.users(id) on delete cascade,
    ad_id uuid not null references public.ads(id) on delete cascade,
    primary key (user_id, ad_id)
);

create table if not exists public.messages (
    id uuid primary key default gen_random_uuid(),
    ad_id uuid not null references public.ads(id) on delete cascade,
    sender_id uuid not null references auth.users(id) on delete cascade,
    receiver_id uuid not null references auth.users(id) on delete cascade,
    content text not null,
    created_at timestamptz not null default now()
);

-- Row Level Security einschalten

alter table public.profiles enable row level security;
alter table public.ads enable row level security;
alter table public.favorites enable row level security;
alter table public.messages enable row level security;

-- Alte Policies entfernen, falls sie vorhanden sind

drop policy if exists "profile read" on public.profiles;
drop policy if exists "profile insert" on public.profiles;
drop policy if exists "profile update" on public.profiles;

drop policy if exists "ads read" on public.ads;
drop policy if exists "ads insert" on public.ads;
drop policy if exists "ads update" on public.ads;
drop policy if exists "ads delete" on public.ads;

drop policy if exists "favorites own" on public.favorites;
drop policy if exists "favorites insert" on public.favorites;
drop policy if exists "favorites delete" on public.favorites;

drop policy if exists "messages read" on public.messages;
drop policy if exists "messages insert" on public.messages;

-- Profile: Anzeigenamen sind öffentlich sichtbar,
-- ändern darf ihn nur der jeweilige Nutzer.

create policy "profile read"
on public.profiles for select
to authenticated
using (true);

create policy "profile insert"
on public.profiles for insert
to authenticated
with check (id = auth.uid());

create policy "profile update"
on public.profiles for update
to authenticated
using (id = auth.uid())
with check (id = auth.uid());

-- Anzeigen: alle angemeldeten Sitzungen dürfen sie sehen.
-- Ändern und löschen darf nur der Eigentümer.

create policy "ads read"
on public.ads for select
to authenticated
using (true);

create policy "ads insert"
on public.ads for insert
to authenticated
with check (owner_id = auth.uid());

create policy "ads update"
on public.ads for update
to authenticated
using (owner_id = auth.uid())
with check (owner_id = auth.uid());

create policy "ads delete"
on public.ads for delete
to authenticated
using (owner_id = auth.uid());

-- Favoriten: nur der jeweilige Nutzer darf sie sehen und verwalten.

create policy "favorites own"
on public.favorites for select
to authenticated
using (user_id = auth.uid());

create policy "favorites insert"
on public.favorites for insert
to authenticated
with check (user_id = auth.uid());

create policy "favorites delete"
on public.favorites for delete
to authenticated
using (user_id = auth.uid());

-- Nachrichten: nur die beiden Gesprächsteilnehmer dürfen sie lesen.
-- Als Absender darf man nur sich selbst eintragen.

create policy "messages read"
on public.messages for select
to authenticated
using (
    sender_id = auth.uid()
    or receiver_id = auth.uid()
);

create policy "messages insert"
on public.messages for insert
to authenticated
with check (
    sender_id = auth.uid()
    and sender_id <> receiver_id
    and exists (
        select 1
        from public.ads
        where ads.id = ad_id
          and (
              (ads.owner_id = receiver_id and sender_id <> ads.owner_id)
              or
              (ads.owner_id = sender_id and receiver_id <> ads.owner_id)
          )
    )
);

-- Öffentlichen Bildspeicher anlegen

insert into storage.buckets (id, name, public)
values ('kleidung', 'kleidung', true)
on conflict (id) do update set public = true;

drop policy if exists "clothing images public read" on storage.objects;
drop policy if exists "clothing images own upload" on storage.objects;
drop policy if exists "clothing images own delete" on storage.objects;

create policy "clothing images public read"
on storage.objects for select
to public
using (bucket_id = 'kleidung');

create policy "clothing images own upload"
on storage.objects for insert
to authenticated
with check (
    bucket_id = 'kleidung'
    and (storage.foldername(name))[1] = auth.uid()::text
);

create policy "clothing images own delete"
on storage.objects for delete
to authenticated
using (
    bucket_id = 'kleidung'
    and (storage.foldername(name))[1] = auth.uid()::text
);

-- Anzeigen und zugehörige Bilder nach 30 Tagen löschen

create or replace function public.delete_old_ads()
returns void
language plpgsql
security definer
set search_path = public, storage
as $$
begin
    delete from storage.objects
    where bucket_id = 'kleidung'
      and name in (
          select image_path
          from public.ads
          where created_at < now() - interval '30 days'
            and image_path is not null
      );

    delete from public.ads
    where created_at < now() - interval '30 days';
end;
$$;

-- Automatische tägliche Ausführung (Supabase muss pg_cron unterstützen)

create extension if not exists pg_cron;

select cron.schedule(
    'tausch-rausch-anzeigen-loeschen',
    '0 3 * * *',
    $$select public.delete_old_ads();$$
);
