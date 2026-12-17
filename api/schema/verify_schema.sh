#!/bin/sh
# Apply every schema file to a scratch database and prove the constraints bite.
#
#   sh api/schema/verify_schema.sh
#
# Why this is not part of tools/check.py. That command runs with nothing
# installed but Python and git, which is what lets continuous integration run it
# on a bare machine. This needs PostgreSQL. So the unit tests cover everything
# that can be checked without a database, and this covers what cannot: that the
# DDL applies at all, and that each constraint refuses the row it exists to
# refuse. Run it after any change to a file in this folder.
#
# It uses the container infra/setup-local.sh starts. Exit status 0 means every
# check passed. Nothing it does touches the real lrt database.
set -e

DB=lrt_schema_verify
CONTAINER=${LRT_DB_CONTAINER:-lrt-db-1}
HERE=$(cd "$(dirname "$0")" && pwd)

if ! docker exec "$CONTAINER" true 2>/dev/null; then
  echo "FAIL: the database container $CONTAINER is not running. Start it with infra/setup-local.sh."
  exit 1
fi

psql_q() { docker exec -i "$CONTAINER" psql -U lrt -d "$DB" -qtA -v ON_ERROR_STOP=1; }

echo "Creating the scratch database $DB"
docker exec -i "$CONTAINER" psql -U lrt -d postgres -q \
  -c "drop database if exists $DB;" -c "create database $DB;" >/dev/null

for f in "$HERE"/0*.sql; do
  echo "Applying $(basename "$f")"
  docker exec -i "$CONTAINER" psql -U lrt -d "$DB" -q -v ON_ERROR_STOP=1 < "$f"
done

fails=0
# Each case runs a statement that must be refused. If psql succeeds, the
# constraint is missing and the check fails.
refuse() {
  name=$1
  shift
  if printf '%s' "$1" | psql_q >/dev/null 2>&1; then
    echo "  FAIL  $name was allowed and should not have been"
    fails=$((fails + 1))
  else
    echo "  ok    $name is refused"
  fi
}

allow() {
  name=$1
  shift
  # The error is kept and printed on failure. Without it a FAIL says only that
  # something was refused, and finding out why means reconstructing the case by
  # hand, which is how an afternoon goes.
  if err=$(printf '%s' "$1" | psql_q 2>&1); then
    echo "  ok    $name is allowed"
  else
    echo "  FAIL  $name was refused and should have been allowed"
    echo "        $(printf '%s' "$err" | head -3 | tr '\n' ' ')"
    fails=$((fails + 1))
  fi
}

echo "Setting up one run"
printf "%s" "insert into analysis_run (run_id, kind, subject_ref, subject_hash, index_version, pipeline_version)
 values ('11111111-1111-1111-1111-111111111111','pipeline','119-hr-8470-ih','abc','ba8270ef','p1');" | psql_q >/dev/null

echo "Gate 9, the reason these records exist"
refuse "a shown bigger-picture row marked untouched with no coverage record" \
"insert into bigger_picture_row (row_id, run_id, ordinal, part, note_plain, note_professional, reach, shown)
 values ('22222222-2222-2222-2222-222222222222','11111111-1111-1111-1111-111111111111',5,'p','x','y','untouched',true);"

refuse "a shown row marked partly with no coverage record" \
"insert into bigger_picture_row (row_id, run_id, ordinal, part, note_plain, note_professional, reach, shown)
 values ('22222222-2222-2222-2222-222222222222','11111111-1111-1111-1111-111111111111',5,'p','x','y','partly',true);"

allow "the same row marked reached, which claims nothing about other law" \
"insert into bigger_picture_row (row_id, run_id, ordinal, part, note_plain, note_professional, reach, shown)
 values ('22222222-2222-2222-2222-222222222222','11111111-1111-1111-1111-111111111111',5,'p','x','y','reached',true);"

refuse "a shown finding claiming an absence with no coverage record" \
"insert into finding (finding_id, run_id, family, kind, title, plain_summary, professional_detail, severity, confidence, claims_absence, shown)
 values ('33333333-3333-3333-3333-333333333333','11111111-1111-1111-1111-111111111111','market','notice','t','p','d','significant','high',true,true);"

echo "Coverage records"
printf "%s" "insert into coverage_record (coverage_id, run_id, claim_actor, claim_duty, claim_subject, claim_kind, verdict, lexical_pass, semantic_pass, searched_at)
 values ('44444444-4444-4444-4444-444444444444','11111111-1111-1111-1111-111111111111','state agencies','get a warrant','third-party data','bigger_picture_row','none_found',true,true,now());
 insert into coverage_source values ('44444444-4444-4444-4444-444444444444','usc','2023');" | psql_q >/dev/null

allow "the untouched row once the search is recorded" \
"insert into bigger_picture_row (row_id, run_id, ordinal, part, note_plain, note_professional, reach, shown, coverage_id)
 values ('55555555-5555-5555-5555-555555555555','11111111-1111-1111-1111-111111111111',6,'p','x','y','untouched',true,'44444444-4444-4444-4444-444444444444');"

refuse "a none_found record that also names a provision" \
"begin; insert into coverage_provision values ('44444444-4444-4444-4444-444444444444','18 U.S.C. 2711(4)','ff','q','states','note'); commit;"

refuse "a coverage record that ran neither search pass" \
"insert into coverage_record (coverage_id, run_id, claim_actor, claim_duty, claim_subject, claim_kind, verdict, lexical_pass, semantic_pass, searched_at)
 values ('66666666-6666-6666-6666-666666666666','11111111-1111-1111-1111-111111111111','a','b','c','finding','none_found',false,false,now());"

refuse "a coverage record whose claim is blank" \
"insert into coverage_record (coverage_id, run_id, claim_actor, claim_duty, claim_subject, claim_kind, verdict, lexical_pass, semantic_pass, searched_at)
 values ('77777777-7777-7777-7777-777777777777','11111111-1111-1111-1111-111111111111','  ','b','c','finding','none_found',true,false,now());"

echo "Other constraints on the analysis records"
refuse "a provision link whose span does not match the length of its quote" \
"insert into provision_link values ('33333333-3333-3333-3333-333333333333','sec3/a',0,4,'the government','trigger');"

refuse "a queued run that already has a finish time" \
"insert into analysis_run (run_id, kind, subject_ref, subject_hash, index_version, pipeline_version, status, finished_at)
 values ('88888888-8888-8888-8888-888888888888','pipeline','x','y','z','p1','queued',now());"

refuse "a second run with the same text, index and pipeline" \
"insert into analysis_run (run_id, kind, subject_ref, subject_hash, index_version, pipeline_version)
 values ('99999999-9999-9999-9999-999999999999','pipeline','119-hr-8470-ih','abc','ba8270ef','p1');"

echo "Stored results (005)"
allow "the same text, index and pipeline in the other register" \
"insert into analysis_run (run_id, kind, subject_ref, subject_hash, index_version, pipeline_version, register)
 values ('99999999-9999-9999-9999-999999999998','pipeline','119-hr-8470-ih','abc','ba8270ef','p1','professional');"

refuse "a second run in the same register" \
"insert into analysis_run (run_id, kind, subject_ref, subject_hash, index_version, pipeline_version, register)
 values ('99999999-9999-9999-9999-999999999997','pipeline','119-hr-8470-ih','abc','ba8270ef','p1','professional');"

refuse "a register that is neither plain nor professional" \
"insert into analysis_run (run_id, kind, subject_ref, subject_hash, index_version, pipeline_version, register)
 values ('99999999-9999-9999-9999-999999999996','pipeline','x','other','ba8270ef','p1','breezy');"

refuse "a stored result that is not finished" \
"insert into analysis_result (run_id, register, result)
 values ('11111111-1111-1111-1111-111111111111','plain','{\"state\": \"over_budget\"}');"

allow "a finished result" \
"insert into analysis_result (run_id, register, result)
 values ('11111111-1111-1111-1111-111111111111','plain','{\"state\": \"done\"}');"

echo "The second register and the library (007)"
refuse "a run from a source that is neither upload nor official" \
"insert into analysis_run (run_id, kind, subject_ref, subject_hash, index_version, pipeline_version, source)
 values ('99999999-9999-9999-9999-999999999995','pipeline','x','src','ba8270ef','p1','somewhere');"

refuse "a second register written with no time" \
"insert into analysis_register (run_id, register, status)
 values ('11111111-1111-1111-1111-111111111111','professional','written');"

refuse "a second register in a state that does not exist" \
"insert into analysis_register (run_id, register, status)
 values ('11111111-1111-1111-1111-111111111111','professional','maybe');"

allow "a pending second register" \
"insert into analysis_register (run_id, register, status)
 values ('11111111-1111-1111-1111-111111111111','professional','pending');"

refuse "a library entry with no reason it may be there" \
"insert into library_entry (entry_id, run_id, subject_hash, index_version, pipeline_version, reason)
 select 'eeeeeeee-0000-0000-0000-000000000001', run_id, subject_hash, index_version,
        pipeline_version, 'because' from analysis_run
  where run_id = '11111111-1111-1111-1111-111111111111';"

allow "a library entry" \
"insert into library_entry (entry_id, run_id, subject_hash, index_version, pipeline_version, reason)
 select 'eeeeeeee-0000-0000-0000-000000000001', run_id, subject_hash, index_version,
        pipeline_version, 'consent' from analysis_run
  where run_id = '11111111-1111-1111-1111-111111111111';"

refuse "a second entry for the same text, index and pipeline" \
"insert into library_entry (entry_id, run_id, subject_hash, index_version, pipeline_version, reason)
 select 'eeeeeeee-0000-0000-0000-000000000002', '99999999-9999-9999-9999-999999999998',
        subject_hash, index_version, pipeline_version, 'consent' from analysis_run
  where run_id = '11111111-1111-1111-1111-111111111111';"

refuse "changing a library entry" \
"update library_entry set title = 'Something else'
  where entry_id = 'eeeeeeee-0000-0000-0000-000000000001';"

refuse "deleting a library entry" \
"delete from library_entry where entry_id = 'eeeeeeee-0000-0000-0000-000000000001';"

refuse "deleting the run of a library entry" \
"delete from analysis_run where run_id = '11111111-1111-1111-1111-111111111111';"

refuse "rewriting the result of a library entry" \
"update analysis_result set result = '{\"state\": \"done\", \"findings\": []}'
  where run_id = '11111111-1111-1111-1111-111111111111';"

refuse "deleting the result of a library entry" \
"delete from analysis_result where run_id = '11111111-1111-1111-1111-111111111111';"

echo "The job queue"
printf "%s" "insert into job (job_id, kind, payload) values
 ('aaaaaaaa-0000-0000-0000-000000000001','analyze','{}'),
 ('aaaaaaaa-0000-0000-0000-000000000002','analyze','{}');" | psql_q >/dev/null

refuse "a running job with no worker holding it" \
"update job set status='running' where job_id='aaaaaaaa-0000-0000-0000-000000000001';"

refuse "a failed job with no reason" \
"update job set status='failed' where job_id='aaaaaaaa-0000-0000-0000-000000000001';"

refuse "more attempts than the job allows" \
"update job set attempts=99 where job_id='aaaaaaaa-0000-0000-0000-000000000001';"

echo "Two workers claiming at once must take different jobs"
claimed=$(printf "%s" "update job set status='running', locked_by='w1', locked_at=now(), attempts=attempts+1
 where job_id = (select job_id from job where status='queued' and run_after <= now()
                 order by priority desc, created_at for update skip locked limit 1)
 returning job_id;
update job set status='running', locked_by='w2', locked_at=now(), attempts=attempts+1
 where job_id = (select job_id from job where status='queued' and run_after <= now()
                 order by priority desc, created_at for update skip locked limit 1)
 returning job_id;" | psql_q | sort -u | wc -l | tr -d ' ')
if [ "$claimed" = "2" ]; then
  echo "  ok    the two claims took different jobs"
else
  echo "  FAIL  the two claims took $claimed distinct job(s), expected 2"
  fails=$((fails + 1))
fi

echo "A checkpoint can be rewritten by a later attempt"
allow "re-checkpointing one unit of one step" \
"insert into job_checkpoint (job_id, step, unit, result) values ('aaaaaaaa-0000-0000-0000-000000000001','S01','','{\"a\":1}')
 on conflict (job_id, step, unit) do update set result=excluded.result, done_at=now();
 insert into job_checkpoint (job_id, step, unit, result) values ('aaaaaaaa-0000-0000-0000-000000000001','S01','','{\"a\":2}')
 on conflict (job_id, step, unit) do update set result=excluded.result, done_at=now();"

echo "Two units of one step are separate checkpoints"
allow "checkpointing two sections of one step" \
"insert into job_checkpoint (job_id, step, unit, result) values ('aaaaaaaa-0000-0000-0000-000000000001','S04','sec-1','{}')
 on conflict (job_id, step, unit) do update set result=excluded.result;
 insert into job_checkpoint (job_id, step, unit, result) values ('aaaaaaaa-0000-0000-0000-000000000001','S04','sec-2','{}')
 on conflict (job_id, step, unit) do update set result=excluded.result;"
units=$(printf "%s" "select count(*) from job_checkpoint where job_id='aaaaaaaa-0000-0000-0000-000000000001' and step='S04';" | psql_q | tr -d ' ')
if [ "$units" = "2" ]; then
  echo "  ok    both units were kept, so a crash in one does not re-run the other"
else
  echo "  FAIL  expected 2 unit checkpoints for the step, got $units"; FAILED=$((FAILED+1))
fi

echo "A step with no units needs nothing from the caller"
allow "checkpointing a single piece step without naming a unit" \
"insert into job_checkpoint (job_id, step, result) values ('aaaaaaaa-0000-0000-0000-000000000001','S07','{}')
 on conflict (job_id, step, unit) do update set result=excluded.result;"

echo "The reaper hands back a job whose worker stopped reporting"
printf "%s" "update job set locked_at = now() - interval '3 hours' where job_id='aaaaaaaa-0000-0000-0000-000000000001';" | psql_q >/dev/null
reaped=$(printf "%s" "update job set status = case when attempts < max_attempts then 'queued'::job_status else 'failed'::job_status end,
 locked_by=null, locked_at=null,
 last_error='worker ' || coalesce(locked_by,'unknown') || ' stopped reporting while holding this job',
 run_after=now()
 where status='running' and locked_at < now() - make_interval(secs => 1800)
 returning status;" | psql_q)
if [ "$reaped" = "queued" ]; then
  echo "  ok    the stuck job went back to the queue"
else
  echo "  FAIL  the stuck job became '$reaped', expected 'queued'"
  fails=$((fails + 1))
fi

echo "Cues, the third thing an analysis can show (D49)"
CUE=33333333-3333-3333-3333-333333333333
RUN=11111111-1111-1111-1111-111111111111

# Deliberately allowed. A question mark tests punctuation, not whether a cue
# asserts, so the database does not refuse this and analysis.check_cue warns
# instead. See the note in 003_cues.sql.
allow "a cue phrased as a statement, which the database does not police" \
"insert into cue (cue_id, run_id, ordinal, pattern_id, fact_plain, fact_professional,
 provenance, question_plain, question_professional)
 values ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb','$RUN',9,'rushed-passage','f','f','Luce 1922',
 'Nobody outside the committee read it.','Was there outside review?');"

refuse "a cue with a blank pattern, which could never reach a reader" \
"insert into cue (cue_id, run_id, ordinal, pattern_id, fact_plain, fact_professional,
 provenance, question_plain, question_professional)
 values ('$CUE','$RUN',1,'   ','f','f','Luce 1922','Did anyone read it?','Was there review?');"

allow "a well formed cue that is not yet shown" \
"insert into cue (cue_id, run_id, ordinal, pattern_id, fact_plain, fact_professional,
 provenance, question_plain, question_professional)
 values ('$CUE','$RUN',1,'rushed-passage','f','f','Luce 1922','Did anyone read it?','Was there review?');"

refuse "showing that cue while no index record stands behind it" \
"update cue set shown = true where cue_id = '$CUE';"

allow "showing it once a record does" \
"insert into cue_record_ref (cue_id, rec_id, source_id, locator, index_version)
 values ('$CUE','r-9','luce-1922','p. 310','ba8270ef');
 update cue set shown = true where cue_id = '$CUE';"

refuse "taking the last record away from a shown cue" \
"delete from cue_record_ref where cue_id = '$CUE';"

echo "The claim_kind enum carries the fourth value"
allow "a coverage record about a cue" \
"insert into coverage_record (coverage_id, run_id, claim_actor, claim_duty, claim_subject,
 claim_kind, verdict, lexical_pass, searched_at)
 values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa','$RUN','a','b','c','cue','none_found',true,now());"

echo "Credits: money is where an error cannot be undone (D82)"
A=aaaa1111-0000-0000-0000-000000000001
H=aaaa1111-0000-0000-0000-00000000000h

allow "an account with an email" \
"insert into account (account_id, kind, email, display_name)
 values ('$A','person','a@example.org','A');"

refuse "a second account with the same email in another case" \
"insert into account (account_id, kind, email) values (gen_random_uuid(),'person','A@EXAMPLE.ORG');"

refuse "a house account with an email" \
"insert into account (account_id, kind, email) values (gen_random_uuid(),'house','h@example.org');"

allow "the house account" \
"insert into account (account_id, kind) values ('aaaa1111-0000-0000-0000-00000000bbbb','house');"

refuse "a second house account" \
"insert into account (account_id, kind) values (gen_random_uuid(),'house');"

echo "  the ledger"
allow "a grant that names who gave it" \
"insert into ledger (account_id, reason, amount_cents, balance_after, granted_by, note)
 values ('$A','grant',500,500,'the project lead','launch credit');"

refuse "a grant with nobody named" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','grant',100,600);"

refuse "an adjustment with no reason written down" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','adjustment',-100,400);"

refuse "a charge written as a positive amount" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','charge',100,600);"

refuse "a refund written as a negative amount" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','refund',-100,400);"

refuse "an entry of zero" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','grant',0,500);"

refuse "spending more than the balance" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','charge',-900,-400);"

refuse "a balance that is not the running total" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','charge',-100,999);"

allow "a charge that leaves the balance correct" \
"insert into ledger (account_id, reason, amount_cents, balance_after)
 values ('$A','charge',-100,400);"

echo "  quotes"
allow "a quote above its own estimate" \
"insert into quote (quote_id, account_id, subject_hash, estimated_units, estimated_cents,
 quoted_cents, margin_basis)
 values ('cccc1111-0000-0000-0000-000000000001','$A','abc',18,65,100,'estimate times 1.5');"

refuse "a quote below its own estimate" \
"insert into quote (quote_id, account_id, subject_hash, estimated_units, estimated_cents,
 quoted_cents, margin_basis)
 values (gen_random_uuid(),'$A','abc',18,100,65,'nonsense');"

refuse "a quote that does not say how its margin was set" \
"insert into quote (quote_id, account_id, subject_hash, estimated_units, estimated_cents,
 quoted_cents, margin_basis)
 values (gen_random_uuid(),'$A','abc',18,65,100,'   ');"

refuse "settling a quote for more than it quoted" \
"update quote set state='settled', settled_cents=150, settled_at=now()
 where quote_id='cccc1111-0000-0000-0000-000000000001';"

allow "settling it for less" \
"update quote set state='settled', settled_cents=80, settled_at=now()
 where quote_id='cccc1111-0000-0000-0000-000000000001';"

docker exec -i "$CONTAINER" psql -U lrt -d postgres -q -c "drop database if exists $DB;" >/dev/null

if [ "$fails" -eq 0 ]; then
  echo "ALL SCHEMA CHECKS PASSED"
  exit 0
fi
echo "$fails SCHEMA CHECK(S) FAILED"
exit 1
