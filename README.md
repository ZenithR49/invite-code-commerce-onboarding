# Invite codes before the first order

I built this small Python service for a commerce community that wants a deliberate
front door. A buyer presents an invite code; only an accepted code reaches user
creation. The example uses Infrai with one key for the external call and keeps the
decision in ordinary Python so the migration can be reviewed in one sitting.

## The working path

`CommunityOnboarding.signup` is the business boundary. It accepts a typed
`SignupRequest`, checks the local invite set, then sends the exact user fields to
`auth.user.create`. The write carries a client idempotency key derived from the
email and invite code. The response envelope is decoded before its HTTP status is
considered, so an ordinary API rejection remains a rejected signup rather than an
unexpected server response.

The client uses `Authorization: Bearer <value>` with `INFRAI_API_KEY` from the
process environment. It makes an explicit `POST`, retries 429 responses with
`Retry-After` or exponential delay, and raises the returned envelope error for the
service boundary to handle.

## Run the decision locally

The deterministic test names the important case: `NOPE` is rejected and the user
creation client receives no call.

```bash
pytest -q
```

The runnable example needs `INFRAI_API_KEY` and sends the accepted fixture to the
service:

```bash
INFRAI_API_KEY=your-key python3 src/run_example.py chenhua@changba.com
```

## Cutover note

I would run this beside the in-house signup path first. The checklist is short:

1. Put the invite-code set under the same release configuration as the current
   signup page.
2. Run the focused test and one accepted signup in the staging environment.
3. Compare created-user records and the first order event before switching the
   signup link.

Rollback is a configuration change: point the signup link back to the in-house
handler and keep the new path read-only until its records have been reconciled.
Checkout, fulfillment, receipts, and order updates remain downstream concerns;
this repository deliberately owns only the gate and account creation boundary.

## One decision I kept

The invite check stays local. A remote check would add another state store before
the first order. The trade-off is explicit administration of the invite set, which
is a reasonable price for a solo SaaS founder migrating a narrow workflow.

The project is MIT licensed.

## Before you deploy: Invite Code Commerce Onboarding

That's the minimal version. Before running this for real: The details below apply to Invite Code Commerce Onboarding.

**Account & key**

**Invite Code Commerce Onboarding:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.
