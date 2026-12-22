# First results by buyer intent

Each pair shares a target intent. **Hit** means the retrieved line supports that target. **Miss** includes plausible but contradictory statements. A dash means search returned nothing.

[Summary and methodology](../README.md) · [Labels](../intents.tsv) · [Rankings](intent.jsonl)

## Offline scanners

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | We need offline scanners at the depot. |
| MiniLM | **Hit** | We need offline scanners at the depot. |
| Hybrid | **Hit** | We need offline scanners at the depot. |
| BM25 OR | **Hit** | We need offline scanners at the depot. |

**Who needs barcode readers to work without internet?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | Our barcode readers must keep working when the warehouse loses connectivity. |
| Hybrid | **Hit** | Our barcode readers must keep working when the warehouse loses connectivity. |
| BM25 OR | **Hit** | Our barcode readers must keep working when the warehouse loses connectivity. |

## Annual pricing

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Can you send annual pricing for our team? |
| MiniLM | **Miss** | Annual pricing is clear. How much for just one month? |
| Hybrid | **Hit** | Can you send annual pricing for our team? |
| BM25 OR | **Hit** | Can you send annual pricing for our team? |

**Which buyers asked how much a full year would cost?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Miss** | Annual pricing is clear. How much for just one month? |
| Hybrid | **Miss** | Annual pricing is clear. How much for just one month? |
| BM25 OR | **Hit** | How much would twelve months of service run us? |

## Data retention

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | What is your data retention period? |
| MiniLM | **Hit** | What is your data retention period? |
| Hybrid | **Hit** | What is your data retention period? |
| BM25 OR | **Hit** | What is your data retention period? |

**Who wants to know how long records are kept?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | What is your data retention period? |
| Hybrid | **Hit** | What is your data retention period? |
| BM25 OR | **Miss** | I read the data retention policy. Who can access those records? |

## Single sign-on

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Single sign-on is a requirement for us. |
| MiniLM | **Hit** | Single sign-on is a requirement for us. |
| Hybrid | **Hit** | Single sign-on is a requirement for us. |
| BM25 OR | **Hit** | Single sign-on is a requirement for us. |

**Which customers require employees to log in through an existing identity provider?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | Staff must sign in using our company identity provider. |
| Hybrid | **Hit** | Staff must sign in using our company identity provider. |
| BM25 OR | **Hit** | Staff must sign in using our company identity provider. |

## Cancel subscription

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Please cancel our subscription today. |
| MiniLM | **Miss** | Do not cancel the subscription. We just need a new billing contact. |
| Hybrid | **Hit** | Please cancel our subscription today. |
| BM25 OR | **Hit** | Please cancel our subscription today. |

**Who wants to stop paying for the service?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | I want to end my membership before you bill me again. |
| Hybrid | **Hit** | I want to end my membership before you bill me again. |
| BM25 OR | **Miss** | I want my money back for the broken unit. |

## Payment extension

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Could we get a payment extension until Friday? |
| MiniLM | **Miss** | The payment extension was unnecessary. We paid early. |
| Hybrid | **Hit** | Could we get a payment extension until Friday? |
| BM25 OR | **Hit** | Could we get a payment extension until Friday? |

**Who needs more time to pay a bill?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Miss** | I want to end my membership before you bill me again. |
| Hybrid | **Miss** | I want to end my membership before you bill me again. |
| BM25 OR | **Miss** | Do not cancel the subscription. We just need a new billing contact. |

## Security review

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | We cannot sign until the security review is complete. |
| MiniLM | **Miss** | We finished the security review and only legal needs to approve now. |
| Hybrid | **Hit** | We cannot sign until the security review is complete. |
| BM25 OR | **Hit** | We cannot sign until the security review is complete. |

**Which deals depend on approval from information security?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Miss** | We finished the security review and only legal needs to approve now. |
| Hybrid | **Miss** | We finished the security review and only legal needs to approve now. |
| BM25 OR | **Miss** | We finished the security review and only legal needs to approve now. |

## Competitor demo

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | We booked a competitor demo next Friday. |
| MiniLM | **Hit** | We booked a competitor demo next Friday. |
| Hybrid | **Hit** | We booked a competitor demo next Friday. |
| BM25 OR | **Hit** | We booked a competitor demo next Friday. |

**Who is scheduling a presentation with a rival vendor?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | We booked a competitor demo next Friday. |
| Hybrid | **Hit** | We booked a competitor demo next Friday. |
| BM25 OR | **Miss** | The invoice error was on a different vendor’s bill. Yours is correct. |

## Bulk discount

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Can you offer a bulk discount for 500 units? |
| MiniLM | **Hit** | Can you offer a bulk discount for 500 units? |
| Hybrid | **Hit** | Can you offer a bulk discount for 500 units? |
| BM25 OR | **Hit** | Can you offer a bulk discount for 500 units? |

**Who is asking for a lower price on a large order?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | Would buying in volume reduce the per-item cost? |
| Hybrid | **Hit** | Would buying in volume reduce the per-item cost? |
| BM25 OR | **Miss** | Single sign-on is a requirement for us. |

## Training budget

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Our training budget is exhausted. |
| MiniLM | **Miss** | Our training budget was approved in full. |
| Hybrid | **Hit** | Our training budget is exhausted. |
| BM25 OR | **Hit** | Our training budget is exhausted. |

**Who cannot afford staff instruction?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | Our training budget is exhausted. |
| Hybrid | **Hit** | Our training budget is exhausted. |
| BM25 OR | **Miss** | Staff must sign in using our company identity provider. |

## Delivery delay

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | A delivery delay is holding up our launch. |
| MiniLM | **Hit** | A delivery delay is holding up our launch. |
| Hybrid | **Hit** | A delivery delay is holding up our launch. |
| BM25 OR | **Hit** | A delivery delay is holding up our launch. |

**Whose shipment is arriving late?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Miss** | We feared a delivery delay but everything arrived on time. |
| Hybrid | **Miss** | We feared a delivery delay but everything arrived on time. |
| BM25 OR | **Miss** | We feared a delivery delay but everything arrived on time. |

## Trial extension

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Can we get a trial extension? |
| MiniLM | **Hit** | Can we get a trial extension? |
| Hybrid | **Hit** | Can we get a trial extension? |
| BM25 OR | **Hit** | Can we get a trial extension? |

**Who wants to evaluate the software for longer before purchasing?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | We need another two weeks to test the app before we buy it. |
| Hybrid | **Hit** | We need another two weeks to test the app before we buy it. |
| BM25 OR | **Miss** | I want my money back for the broken unit. |

## Export csv

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Can I export contacts to CSV? |
| MiniLM | **Hit** | Can I export contacts to CSV? |
| Hybrid | **Hit** | Can I export contacts to CSV? |
| BM25 OR | **Hit** | Can I export contacts to CSV? |

**Who needs to download spreadsheet-compatible customer records?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | We need a way to save all our clients in a spreadsheet. |
| Hybrid | **Hit** | We need a way to save all our clients in a spreadsheet. |
| BM25 OR | **Miss** | I read the data retention policy. Who can access those records? |

## Mobile app

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Our reps need a mobile app for site visits. |
| MiniLM | **Hit** | Our reps need a mobile app for site visits. |
| Hybrid | **Hit** | Our reps need a mobile app for site visits. |
| BM25 OR | **Hit** | Our reps need a mobile app for site visits. |

**Who requires phone access while away from the office?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | The field team must access orders from their phones on the road. |
| Hybrid | **Hit** | The field team must access orders from their phones on the road. |
| BM25 OR | **Hit** | The field team must access orders from their phones on the road. |

## Refund request

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Please process my refund request. |
| MiniLM | **Hit** | Please process my refund request. |
| Hybrid | **Hit** | Please process my refund request. |
| BM25 OR | **Hit** | Please process my refund request. |

**Who is asking for their money back?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | I want my money back for the broken unit. |
| Hybrid | **Hit** | I want my money back for the broken unit. |
| BM25 OR | **Hit** | I want my money back for the broken unit. |

## Legal approval

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | We still need legal approval before signing. |
| MiniLM | **Miss** | Legal approval came through yesterday. We are ready. |
| Hybrid | **Hit** | We still need legal approval before signing. |
| BM25 OR | **Hit** | We still need legal approval before signing. |

**Which buyers are waiting on their lawyers to sign off?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | Our attorneys have yet to clear the agreement. |
| Hybrid | **Hit** | Our attorneys have yet to clear the agreement. |
| BM25 OR | **Miss** | We are fine without single sign-on. Can we set password rules? |

## Weekend support

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | Weekend support is essential for our stores. |
| MiniLM | **Hit** | Weekend support is essential for our stores. |
| Hybrid | **Hit** | Weekend support is essential for our stores. |
| BM25 OR | **Hit** | Weekend support is essential for our stores. |

**Who needs technical help on Saturdays or Sundays?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | We need someone to troubleshoot outages on Sundays. |
| Hybrid | **Hit** | We need someone to troubleshoot outages on Sundays. |
| BM25 OR | **Hit** | We need someone to troubleshoot outages on Sundays. |

## Invoice error

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | There is an invoice error on the last order. |
| MiniLM | **Miss** | The invoice error was on a different vendor’s bill. Yours is correct. |
| Hybrid | **Hit** | There is an invoice error on the last order. |
| BM25 OR | **Hit** | There is an invoice error on the last order. |

**Who reports a mistake on their bill?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Miss** | The invoice error was on a different vendor’s bill. Yours is correct. |
| Hybrid | **Miss** | The invoice error was on a different vendor’s bill. Yours is correct. |
| BM25 OR | **Miss** | The invoice error was on a different vendor’s bill. Yours is correct. |

## Renew contract

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Miss** | We have decided against renewing the contract. |
| MiniLM | **Hit** | We plan to renew the contract next month. |
| Hybrid | **Miss** | We have decided against renewing the contract. |
| BM25 OR | **Miss** | We have decided against renewing the contract. |

**Who intends to continue the agreement for another term?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | Please keep our agreement going for one more year. |
| Hybrid | **Hit** | Please keep our agreement going for one more year. |
| BM25 OR | **Hit** | Please keep our agreement going for one more year. |

## Local hosting

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | **Hit** | We require local hosting inside our facility. |
| MiniLM | **Hit** | We require local hosting inside our facility. |
| Hybrid | **Hit** | We require local hosting inside our facility. |
| BM25 OR | **Hit** | We require local hosting inside our facility. |

**Who requires the software to run on their own servers?**

| Method | First result | Buyer statement |
| --- | --- | --- |
| BM25 | — | |
| MiniLM | **Hit** | The application must run on machines we own in our data center. |
| Hybrid | **Hit** | The application must run on machines we own in our data center. |
| BM25 OR | **Hit** | The application must run on machines we own in our data center. |
