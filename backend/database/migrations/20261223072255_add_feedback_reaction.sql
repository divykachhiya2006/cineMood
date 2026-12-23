-- Keep historical choices and the existing PostgREST write contract intact.
alter table public.feedback_events
  add column reaction text generated always as (
    case choice
      when 'Good match' then 'good_fit'
      when 'Loved it' then 'good_fit'
      when 'Poor match' then 'not_for_me'
      when 'Already watched' then 'already_seen'
    end
  ) stored not null;
