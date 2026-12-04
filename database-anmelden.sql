-- Profile der angemeldeten Nutzer
create table if not exists public.profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    name text,
    klasse text,
    created_at timestamptz not null default now()
);

-- Anzeigen
create table if not exists public.ads (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    category text not null,
    mode text not null check (mode in ('Tauschen', 'Kaufen', 'Beides')),
    price text,
    description text,
    image_path text,
    created_at timestamptz not null default now()
);

-- Favoriten
create table if not exists public.favorites (
    user_id uuid not null references auth.users(id) on delete cascade,
    ad_id uuid not null references public.ads(id) on delete cascade,
    created_at timestamptz not null default now(),
    primary key (user_id, ad_id)
);

-- Nachrichten
create table if not exists public.messages (
    id uuid primary key default gen_random_uuid(),
    sender_id uuid not null references auth.users(id) on delete cascade,
    receiver_id uuid not null references auth.users(id) on delete cascade,
    ad_id uuid references public.ads(id) on delete set null,
    message text not null,
    created_at timestamptz not null default now()
);

-- Row Level Security einschalten
alter table public.profiles enable row level security;
alter table public.ads enable row level security;
alter table public.favorites enable row level security;
alter table public.messages enable row level security;

-- Profile: Nutzer dürfen ihr eigenes Profil lesen und bearbeiten
create policy "Profile lesen"
on public.profiles for select
to authenticated
using (true);

create policy "Eigenes Profil anlegen"
on public.profiles for insert
to authenticated
with check (auth.uid() = id);

create policy "Eigenes Profil bearbeiten"
on public.profiles for update
to authenticated
using (auth.uid() = id)
with check (auth.uid() = id);

-- Anzeigen: alle angemeldeten Nutzer dürfen aktive Anzeigen sehen
create policy "Anzeigen lesen"
on public.ads for select
to authenticated
using (true);

create policy "Eigene Anzeigen erstellen"
on public.ads for insert
to authenticated
with check (auth.uid() = user_id);

create policy "Eigene Anzeigen bearbeiten"
on public.ads for update
to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

create policy "Eigene Anzeigen löschen"
on public.ads for delete
to authenticated
using (auth.uid() = user_id);

-- Favoriten: nur eigene Favoriten
create policy "Eigene Favoriten lesen"
on public.favorites for select
to authenticated
using (auth.uid() = user_id);

create policy "Eigene Favoriten speichern"
on public.favorites for insert
to authenticated
with check (auth.uid() = user_id);

create policy "Eigene Favoriten löschen"
on public.favorites for delete
to authenticated
using (auth.uid() = user_id);

-- Nachrichten: nur Sender und Empfänger dürfen sie lesen
create policy "Eigene Nachrichten lesen"
on public.messages for select
to authenticated
using (
    auth.uid() = sender_id or auth.uid() = receiver_id
);

create policy "Nachrichten senden"
on public.messages for insert
to authenticated
with check (auth.uid() = sender_id);

-- Bilder-Speicher anlegen
insert into storage.buckets (id, name, public)
values ('kleidung', 'kleidung', true)
on conflict (id) do nothing;

create policy "Bilder ansehen"
on storage.objects for select
to authenticated
using (bucket_id = 'kleidung');

create policy "Eigene Bilder hochladen"
on storage.objects for insert
to authenticated
with check (
    bucket_id = 'kleidung'
    and (storage.foldername(name))[1] = auth.uid()::text
);

create policy "Eigene Bilder löschen"
on storage.objects for delete
to authenticated
using (
    bucket_id = 'kleidung'
    and (storage.foldername(name))[1] = auth.uid()::text
);

-- Anzeigen nach 30 Tagen löschen
create or replace function public.delete_old_ads()
returns void
language sql
security definer
set search_path = public
as $$
    delete from public.ads
    where created_at < now() - interval '30 days';
$$;
