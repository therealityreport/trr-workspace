"""Collect dated Instagram observations locally, using TRR data before public lookups."""

from __future__ import annotations

import argparse
import csv
import fcntl
import json
import re
import sqlite3
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
import psycopg2
import requests
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor

BACKEND = Path(__file__).resolve().parents[1] / "TRR-Backend"
sys.path.insert(0, str(BACKEND))
from trr_backend.db.connection import resolve_database_url_candidate_details  # noqa: E402
from trr_backend.socials.socialblade.service import sanitize_socialblade_handle  # noqa: E402

EASTERN = ZoneInfo("America/New_York")
ARCHIVE = Path.home() / "Library/Application Support/TRR/instagram-daily.sqlite3"


def tracked_accounts(cursor) -> dict[str, str | None]:
    cursor.execute(
        """
        select account_handle as handle, null::uuid as person_id from social.shared_account_sources
        where platform = 'instagram' and is_active
        union all
        select url, case when entity_type = 'person' then entity_id end from core.entity_links
        where status = 'approved' and link_kind = 'instagram'
        union all
        select coalesce(nullif(external_ids->>'instagram', ''), external_ids->>'instagram_id'), null
        from core.shows where external_ids ?| array['instagram','instagram_id']
        union all
        select coalesce(nullif(o.instagram_handle, ''), nullif(p.external_ids->>'instagram', ''),
                        nullif(p.external_ids->>'instagram_id', ''), t.instagram_id), p.id
        from core.people p
        left join core.people_overrides o on o.person_id = p.id
        left join core.cast_tmdb t on t.person_id = p.id
        where exists (select 1 from core.credits c where c.person_id = p.id
                      and lower(c.credit_category) in ('self','cast','guest'))
        union all
        select account_handle, person_id from pipeline.socialblade_growth_data where platform = 'instagram'
        """
    )
    owners: dict[str, set[str]] = {}
    for row in cursor.fetchall():
        handle = sanitize_socialblade_handle(
            str(row["handle"] or ""), platform="instagram"
        )
        if re.fullmatch(r"[a-z0-9._]{1,30}", handle):
            people = owners.setdefault(handle, set())
            if row["person_id"]:
                people.add(str(row["person_id"]))
    return {
        handle: next(iter(people)) if len(people) == 1 else None
        for handle, people in owners.items()
    }


def account_labels(cursor, accounts):
    cursor.execute(
        """
        select p.id::text as person_id, p.full_name, s.name as show_name
        from core.people p left join core.credits c on c.person_id=p.id
            and lower(c.credit_category) in ('self','cast','guest')
        left join core.shows s on s.id=c.show_id where p.id=any(%s::uuid[])
    """,
        ([person for person in accounts.values() if person],),
    )
    people = {}
    cast_shows = {}
    for row in cursor.fetchall():
        person = row["person_id"]
        people[person] = row["full_name"]
        if row["show_name"]:
            cast_shows.setdefault(person, set()).add(row["show_name"])
    shows = {h: set(cast_shows.get(person, ())) for h, person in accounts.items()}
    cursor.execute("""
        select el.url as handle, s.name from core.entity_links el
        join core.shows s on s.id=coalesce(el.show_id,case when el.entity_type='show' then el.entity_id end)
        where el.status='approved' and el.link_kind='instagram'
        union all select coalesce(nullif(external_ids->>'instagram',''), external_ids->>'instagram_id'), name
        from core.shows where external_ids ?| array['instagram','instagram_id']
    """)
    for row in cursor.fetchall():
        handle = sanitize_socialblade_handle(
            str(row["handle"] or ""), platform="instagram"
        )
        if handle in shows:
            shows[handle].add(row["name"])
    return [
        (handle, people.get(person), " | ".join(sorted(shows[handle])))
        for handle, person in accounts.items()
    ]


def save(db, handle, stamp, source, metrics):
    metrics = {k: v for k, v in metrics.items() if v is not None and v != ""}
    if not metrics:
        return
    db.execute(
        """insert into observations values (?,?,?,?,?)
           on conflict(handle, day, source) do update set
           observed_at=excluded.observed_at, metrics=excluded.metrics
           where excluded.observed_at >= observations.observed_at""",
        (
            handle,
            stamp.astimezone(EASTERN).date().isoformat(),
            source,
            stamp.astimezone(UTC).isoformat(),
            json.dumps(metrics),
        ),
    )


def import_existing(cursor, db, accounts):
    cursor.execute(
        """
        select account_handle, scraped_at, profile_stats, rankings
        from pipeline.socialblade_growth_snapshots
        where platform='instagram' and stats_refreshed and lower(account_handle)=any(%s)
        union all
        select g.account_handle, g.scraped_at, g.profile_stats, g.rankings
        from pipeline.socialblade_growth_data g
        where g.platform='instagram' and g.stats_refreshed and lower(g.account_handle)=any(%s)
          and not exists (select 1 from pipeline.socialblade_growth_snapshots s
              where s.platform=g.platform and lower(s.account_handle)=lower(g.account_handle)
                    and s.scraped_at=g.scraped_at and s.stats_refreshed)
        order by scraped_at
    """,
        (list(accounts), list(accounts)),
    )
    for row in cursor.fetchall():
        save(
            db,
            row["account_handle"].lower(),
            row["scraped_at"],
            "socialblade",
            {**(row["profile_stats"] or {}), **(row["rankings"] or {})},
        )
    cursor.execute(
        """
        select normalized_username, last_scraped_at, followers_count, follows_count, posts_count
        from social.instagram_profiles where normalized_username=any(%s) and last_scraped_at is not null
        order by last_scraped_at
    """,
        (list(accounts),),
    )
    for row in cursor.fetchall():
        save(
            db,
            row["normalized_username"],
            row["last_scraped_at"],
            "instagram_profile",
            {
                "followers": row["followers_count"],
                "following": row["follows_count"],
                "media_count": row["posts_count"],
            },
        )


def public_profile(handle):
    response = requests.get(
        f"https://www.instagram.com/{handle}/", timeout=(5, 15), allow_redirects=False
    )
    if response.status_code != 200:
        return response.status_code, {}
    soup = BeautifulSoup(response.content, "html.parser")
    meta = soup.find("meta", property="og:description")
    title = soup.find("meta", property="og:title")
    if not title or f"(@{handle})" not in title.get("content", "").lower():
        return 200, {}
    desc = meta.get("content", "") if meta else ""
    metrics = {}
    for name, key in (
        ("Followers", "followers"),
        ("Following", "following"),
        ("Posts", "media_count"),
    ):
        match = re.search(r"([0-9][0-9,.]*[KMB]?)\s+" + name + r"\b", desc, re.I)
        if match:
            value = match[1].replace(",", "")
            if value.isdigit():
                metrics[key] = int(value)
            else:
                metrics[key + "_display"] = match[1]
    return 200, metrics


def embed_metrics(html, handle):
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script"):
        text = script.string or ""
        if "contextJSON" not in text:
            continue
        candidates = [text]
        if '"contextJSON":' not in text:
            for token in re.finditer(r'"(?:[^"\\]|\\.)*"', text):
                if "contextJSON" in token[0]:
                    try:
                        candidates.append(json.loads(token[0]))
                    except ValueError:
                        continue
        for inner in candidates:
            try:
                field = re.search(r'"contextJSON"\s*:\s*', inner)
                if not field:
                    continue
                embedded, _ = json.JSONDecoder().raw_decode(inner[field.end() :])
                profile = json.loads(embedded)["context"]
            except (ValueError, KeyError, TypeError):
                continue
            if (
                not isinstance(profile, dict)
                or str(profile.get("username", "")).lower() != handle
            ):
                continue
            result = {
                "followers": profile.get("followers_count"),
                "media_count": profile.get("posts_count"),
            }
            likes, comments, pairs = [], [], []
            for media in profile.get("graphql_media") or []:
                post = media.get("shortcode_media") or {}
                like = (post.get("edge_liked_by") or {}).get("count")
                comment = (post.get("edge_media_to_comment") or {}).get("count")
                has_like = (
                    isinstance(like, int)
                    and like >= 0
                    and not post.get("like_and_view_counts_disabled")
                )
                has_comment = isinstance(comment, int) and comment >= 0
                if has_like:
                    likes.append(like)
                if has_comment:
                    comments.append(comment)
                if has_like and has_comment:
                    pairs.append(like + comment)
            for key, sample in (
                ("average_likes", likes),
                ("average_comments", comments),
            ):
                if sample:
                    result[key] = round(sum(sample) / len(sample), 2)
                    result[key + "_sample_size"] = len(sample)
            if pairs and result["followers"]:
                result["engagement_rate_pct"] = round(
                    100 * sum(pairs) / len(pairs) / result["followers"], 4
                )
                result["engagement_sample_size"] = len(pairs)
            return {k: v for k, v in result.items() if v is not None}
    return {}


def current_post_averages(cursor, db, accounts):
    # Compute a same-day sample from already observed catalog posts. Older post
    # measurements retain their original dates and never stand in for today's.
    cursor.execute(
        """
        with sampled as (
            select source_account, likes, comments_count, last_seen_at,
                   row_number() over (partition by lower(source_account) order by posted_at desc nulls last, source_id) as n
            from social.instagram_account_catalog_posts
            where lower(source_account) = any(%s)
              and last_seen_at >= date_trunc('day', now(), 'America/New_York')
              and posted_at is not null
              and jsonb_typeof(raw_data->'like_count')='number'
              and jsonb_typeof(raw_data->'comment_count')='number' 
              and not coalesce(raw_data->>'likes_hidden' = 'true', false)
              and not coalesce(raw_data->>'like_and_view_counts_disabled' = 'true', false)
        ) select lower(source_account) as handle, max(last_seen_at) as observed_at,
                 avg(likes) as average_likes, avg(comments_count) as average_comments, count(*) as sample_size
          from sampled where n <= 20 group by lower(source_account)
    """,
        (list(accounts),),
    )
    for row in cursor.fetchall():
        save(
            db,
            row["handle"],
            row["observed_at"],
            "trr_catalog_sample",
            {
                "average_likes": float(row["average_likes"]),
                "average_comments": float(row["average_comments"]),
                "sample_size": row["sample_size"],
            },
        )


def export_daily(db, day):
    """One row per eligible account and source, with explicit gaps and observation times."""
    target = ARCHIVE.with_name("instagram-daily-" + day + ".csv")
    metrics = (
        "followers",
        "followers_display",
        "following",
        "following_display",
        "media_count",
        "media_count_display",
        "average_likes",
        "average_comments",
        "average_likes_sample_size",
        "average_comments_sample_size",
        "sample_size",
        "engagement_rate_pct",
        "engagement_sample_size",
        "engagement_rate",
        "grade",
        "sb_rank",
        "followers_rank",
        "engagement_rate_rank",
    )
    rows = db.execute(
        """
        select a.handle, a.person_id, l.person, l.shows, o.source, o.observed_at, o.metrics from tracked_accounts a
        left join account_labels l on l.day=a.day and l.handle=a.handle
        left join observations o on o.day = a.day and o.handle = a.handle
        where a.day = ? order by a.handle, o.source
    """,
        (day,),
    )
    temporary = target.with_suffix(".csv.tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream)
        out.writerow(
            (
                "date",
                "handle",
                "person_id",
                "person",
                "shows",
                "source",
                "observed_at",
                *metrics,
            )
        )
        for handle, person, name, shows, source, stamp, data in rows:
            values = json.loads(data or "{}")
            out.writerow(
                (
                    day,
                    handle,
                    person,
                    name,
                    shows,
                    source or "missing",
                    stamp,
                    *(values.get(k) for k in metrics),
                )
            )
    temporary.replace(target)
    return target


def run(max_requests):
    load_dotenv(BACKEND / ".env", override=False)
    dsn = resolve_database_url_candidate_details()[0]["url"]
    uri = urlsplit(dsn)
    ref = "vwxfvzutyufrkhfgoeaa"
    if not (
        uri.hostname == f"db.{ref}.supabase.co"
        or (
            (uri.hostname or "").endswith(".pooler.supabase.com")
            and uri.username == f"postgres.{ref}"
        )
    ):
        raise RuntimeError("Expected the trr-core read connection")
    day = datetime.now(EASTERN).date().isoformat()
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(ARCHIVE, timeout=30) as db:
        db.execute("""create table if not exists observations(handle text, day text, source text,
                   observed_at text, metrics text, primary key(handle,day,source))""")
        db.execute(
            "create table if not exists attempts(handle text primary key, last_attempt text, result text)"
        )
        with psycopg2.connect(
            dsn,
            connect_timeout=8,
            options="-c default_transaction_read_only=on -c statement_timeout=30000",
        ) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                accounts = tracked_accounts(cursor)
                with (
                    BACKEND.parent / "config/instagram-daily-roster.csv"
                ).open() as roster:
                    overrides = list(csv.DictReader(roster))
                for row in overrides:
                    person_id = accounts.pop(row["previous_handle"], None)
                    accounts[row["handle"]] = accounts.get(row["handle"]) or person_id
                labels = account_labels(cursor, accounts)
                by_handle = {
                    h: (name, set(shows.split(" | ")) if shows else set())
                    for h, name, shows in labels
                }
                for row in overrides:
                    name, shows = by_handle[row["handle"]]
                    shows.update(filter(None, row["show"].split(" | ")))
                    by_handle[row["handle"]] = (name or row["name"], shows)
                labels = [
                    (h, name, " | ".join(sorted(shows)))
                    for h, (name, shows) in by_handle.items()
                ]
                import_existing(cursor, db, accounts)
                current_post_averages(cursor, db, accounts)
        db.execute("""create table if not exists tracked_accounts(
                   day text, handle text, person_id text, primary key(day,handle))""")
        db.execute("""create table if not exists account_labels(day text, handle text, person text,
                    shows text, primary key(day,handle))""")
        db.executemany(
            "insert or replace into account_labels values(?,?,?,?)",
            [(day, *label) for label in labels],
        )
        db.execute("delete from tracked_accounts where day=?", (day,))
        db.executemany(
            "insert or replace into tracked_accounts values(?,?,?)",
            [(day, handle, person_id) for handle, person_id in accounts.items()],
        )
        db.commit()
        complete = {
            r[0]
            for r in db.execute(
                "select handle from observations where day=? and source in ('instagram_embed','socialblade') and json_extract(metrics,'$.average_likes') is not null and json_extract(metrics,'$.average_comments') is not null",
                (day,),
            )
        }
        profile_observed = {
            r[0]
            for r in db.execute(
                "select handle from observations where day=? and source in ('instagram_public','socialblade')",
                (day,),
            )
        }
        attempts = {
            r[0]: r[1] for r in db.execute("select handle,last_attempt from attempts")
        }
        pending = sorted(
            accounts.keys() - complete, key=lambda h: (attempts.get(h, ""), h)
        )
        stop = None
        calls = 0
        consecutive_failures = 0
        for handle in pending[:max_requests]:
            stamp = datetime.now(UTC)
            calls += 1
            try:
                embed = requests.get(
                    f"https://www.instagram.com/{handle}/embed/",
                    timeout=(5, 15),
                    allow_redirects=False,
                )
                code = embed.status_code
                metrics = embed_metrics(embed.content, handle) if code == 200 else {}
                has_embed = bool(metrics)
                if has_embed:
                    save(db, handle, stamp, "instagram_embed", metrics)
                if code in (200, 404) and handle not in profile_observed:
                    code, metrics = public_profile(handle)
                else:
                    metrics = {}
                result = str(code)
                consecutive_failures = consecutive_failures + 1 if code >= 500 else 0
                if metrics:
                    save(db, handle, stamp, "instagram_public", metrics)
                elif code in {401, 403, 429}:
                    stop = f"Instagram returned HTTP {code}"
                elif code in {301, 302, 303, 307, 308}:
                    result = "redirect"
                else:
                    result = (
                        "observed embed"
                        if has_embed
                        else f"no profile metrics ({code})"
                    )
            except (requests.RequestException, ValueError):
                result = "public lookup unavailable"
                consecutive_failures += 1
            if consecutive_failures >= 3:
                stop = "Three consecutive public lookups failed"
            db.execute(
                "insert or replace into attempts values(?,?,?)",
                (handle, stamp.isoformat(), result),
            )
            db.commit()
            if stop:
                break
            time.sleep(0.5)
        observed = {
            r[0]
            for r in db.execute(
                "select distinct handle from observations where day=?", (day,)
            )
        }
        avg_count = db.execute(
            """select count(distinct handle) from observations where day=? and
                    json_extract(metrics,'$.average_likes') is not null and json_extract(metrics,'$.average_comments') is not null""",
            (day,),
        ).fetchone()[0]
        report = export_daily(db, day)
        print(
            json.dumps(
                {
                    "date": day,
                    "eligible": len(accounts),
                    "observed_today": len(observed & accounts.keys()),
                    "with_both_averages_today": avg_count,
                    "dated_observations": db.execute(
                        "select count(*) from observations"
                    ).fetchone()[0],
                    "accounts_attempted": calls,
                    "stop_reason": stop,
                    "archive": str(ARCHIVE),
                    "report": str(report),
                }
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-requests", type=int, default=None)
    max_requests = parser.parse_args().max_requests
    if max_requests is not None and max_requests < 0:
        parser.error("--max-requests must be nonnegative")
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with ARCHIVE.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("A daily Instagram collection is already running")
        run(max_requests)
