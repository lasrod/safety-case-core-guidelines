# Safety Case Core Guidelines

## Purpose

This document consolidates review guidance for safety cases into one guideline-based review framework that can be cited during reviews.

The intent is to make review findings shorter, more consistent, and better anchored in external sources. Instead of writing `this claim is vague`, a reviewer should be able to cite a guideline ID and rely on this guideline for the explanation, rationale, and example.

This guideline deliberately follows a structured format:
- short guideline IDs
- one clear point per entry
- explanation of why the point matters
- review prompts and examples
- an explicit reference basis for the item

## Source policy

These guidelines draw on several source classes. The wording in this document is intended to paraphrase source material and established practice rather than reproduce source text. Direct quotations should be avoided unless they are brief, explicitly marked, and clearly attributed.

These guidelines draw on several source classes:

1. **Normative / regulatory sources**  
   Used where an item operationalizes a stated requirement or accepted regulatory expectation.  
   Examples: UL 4600, ISO/IEC/IEEE 15026-2, IEC 61508, ISO 26262, ISO 21448, ISO/PAS 8800, UNECE ADS regulations and guidance.

2. **Argumentation / assurance-structure sources**  
   Used where an item concerns claims, arguments, context, assumptions, evidence, traceability, or case architecture.  
   Examples: GSN Community Standard v3, CAE guidance, OMG SACM.

3. **Cross-domain safety-case practice sources**  
   Used where an item reflects established safety-case development, review, maintenance, and challenge practice across industries.  
   Examples: ONR Safety Assessment Principles and TAGs, EASA guidance, UK MOD RA 1205, NPSA guidance.

4. **Research / explanatory sources**  
   Used where an item concerns common argument defects, evidence sufficiency, reusable argument patterns, confidence, or review methods.  
   Examples: Kelly & McDermid, Hawkins et al., Weaver et al., Greenwell et al.

<!-- BEGIN GENERATED: reference-sources -->
### Reference sources

The edition each source was consulted in, which the clause numbers cited in the guidelines refer to. Where it is not recorded, the entry says so.

- **UL 4600**: *UL 4600, Standard for Evaluation of Autonomous Products*. Edition consulted: Edition 3 (2023). <https://www.shopulstandards.com/ProductDetail.aspx?productid=UL4600>
- **ISO/IEC/IEEE 15026-2:2022**: *Systems and software engineering — Systems and software assurance — Part 2: Assurance case*. Edition consulted: 2022. ISO/IEC/IEEE 15026-2:2022.
- **ISO 21448:2022**: *Road vehicles — Safety of the intended functionality*. Edition consulted: 2022. ISO 21448:2022.
- **OMG SACM 2.3**: *Structured Assurance Case Metamodel (SACM)*. Edition consulted: Version 2.3. <https://www.omg.org/spec/SACM/>
- **GSN v3**: *Goal Structuring Notation Community Standard*. Edition consulted: Version 3 (2021). SCSC-141C. <https://scsc.uk/scsc-141c>
- **UNECE ADS safety case clauses**: *UNECE WP.29 / GRVA requirements and guidance for automated driving systems*. The document and its version are not recorded. The ADS regulation, its global technical regulation and the GRVA guidance on safety cases have each been revised; the clauses cited are on safety cases, simulation credibility and assumptions.
- **CAE guidance**: *Claims, Arguments and Evidence (CAE) framework*. Edition consulted: Unversioned website, reconsulted on 27 December 2026 (original consultation date unknown). <https://claimsargumentsevidence.org/>
- **CAE Concepts / Building Blocks**: *CAE concepts and building blocks*. The publisher, document and version are not recorded.
- **CAE Defeaters**: *CAE defeaters*. The publisher, document and version are not recorded.
- **CAE Review and Challenge**: *CAE review and challenge*. The publisher, document and version are not recorded.
- **ONR**: *Office for Nuclear Regulation guidance on safety cases: claims, arguments and evidence*. The guide and its issue are not recorded.
- **ONR SAPs**: *Office for Nuclear Regulation, Safety Assessment Principles for Nuclear Facilities*. The edition and revision are not recorded.
- **EASA guidance**: *EASA guidance on safety cases*. The document and its issue are not recorded.
- **NPSA CAE Concepts**: *NPSA (formerly CPNI) guidance on Claims, Arguments and Evidence*. The guide and its version are not recorded.
- **RA 1205**: *UK Military Aviation Authority, Regulatory Article 1205: Air System Safety Cases*. Edition consulted: Issue 8. <https://www.gov.uk/government/publications/regulatory-article-ra-1205-air-system-safety-cases>
- **AVSC CSE**: *AVSC Best Practice for Assessment of Automated Driving System-Dedicated Vehicles (ADS-DVs) Safety Case Claims Supported by Evidence (CSE)*. Edition consulted: October 2025. AVSC-D-04-2025. <https://saemobilus.sae.org/reports/avsc-best-practice-assessment-automated-driving-system-dedicated-vehicles-ads-dvs-safety-case-claims-supported-evidence-cse-avsc-d-04-2025>
- **HSE review guidance**: *Health and Safety Executive guidance on reviewing safety cases*. The document and its version are not recorded.
- **Greenwell et al. 2006**: William S. Greenwell, John C. Knight, C. Michael Holloway, Jacob J. Pease, *A Taxonomy of Fallacies in System Safety Arguments*, Proceedings of the 24th International System Safety Conference (ISSC 2006). Edition consulted: 2006. <https://ntrs.nasa.gov/citations/20060027794>
- **Weaver et al.**: R. A. Weaver, J. A. McDermid, T. P. Kelly, *Software Safety Arguments: Towards a Systematic Categorisation of Evidence*, Proceedings of the 20th International System Safety Conference (ISSC 2002). Edition consulted: 2002. <https://www.scsc.uk/documents/acwg/tpk/Software_Safety_Arguments_Towards_a_Syst.pdf>
- **Hawkins et al.**: Richard Hawkins, Tim Kelly, John Knight, Patrick Graydon, *A New Approach to Creating Clear Safety Arguments*, Advances in Systems Safety: Proceedings of the Nineteenth Safety-Critical Systems Symposium (SSS 2011), Springer. Edition consulted: 2011. [doi:10.1007/978-0-85729-133-2_1](https://doi.org/10.1007/978-0-85729-133-2_1)
<!-- END GENERATED: reference-sources -->


## License

© 2026 Jesper Brännström

This work is licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0).

To view a copy of this license, visit https://creativecommons.org/licenses/by/4.0/


## Guideline ID scheme

- CL.x - Claim guidance
- AR.x - Argument structure and decomposition guidance
- EV.x - Evidence guidance
- SU.x - Sufficiency, uncertainty, and pitfall guidance
- LF.x - Logical fallacy guidance
- RD.x - Rhetorical device guidance

## Recommended template

Each guideline entry should keep this shape:

### CL.n: Guideline title

**Guideline**
One sentence stating what shall be done or avoided.

**Why**
Why the guideline matters for argument quality and review quality.

**Review prompts**
- Questions a reviewer should ask when applying the guideline.

**Example**
- Direct and realistic bad and better patterns.

**References**
- List the applicable source references only.

## How to use the guidelines in reviews

[Follow a review from a test report to a finding](docs/review-approach.md) or explore [why SCCG asks for particular information](docs/architecture.md).

Example review comments:

- `CL.4`: Claim is structurally ambiguous. Reword so the object and property are clear.
- `AR.2`: The decomposition rule is hidden in the claim text. Make the strategy explicit.
- `EV.4`: Evidence reference is too broad. Point to the exact section, figure, table, or dataset actually used.
- `SU.6`: Operational feedback includes potentially contrary evidence, but the argument dismisses it without a defensible basis.
- `LF.3`: This branch argues from ignorance; absence of discovered evidence is being treated as evidence of absence.
- `RD.4`: The wording uses promotional language that makes the claim sound stronger than it is.

Engineers integrating SCCG into tools should use the generated [tool integration documentation]({{ '/tool-integration.html' | relative_url }}).

<!-- BEGIN GENERATED: quick-index -->
## Quick index

<div class="quick-index" markdown="1">


### CL. Claim guidance



- [`CL.1` Write each claim as a falsifiable proposition](#cl1)

- [`CL.2` Put one main claim in one goal](#cl2)

- [`CL.3` Avoid the essay-in-the-box](#cl3)

- [`CL.4` Avoid ambiguity and overloaded wording](#cl4)

- [`CL.5` Bound vague and universal qualifiers](#cl5)

- [`CL.6` Do not mix different logical steps in one claim](#cl6)



### AR. Argument structure and decomposition guidance



- [`AR.1` Let structure carry the argument](#ar1)

- [`AR.2` State the inference step explicitly](#ar2)

- [`AR.4` Match claim precision to the level of the argument](#ar4)

- [`AR.5` Keep scope and terminology consistent across decomposition](#ar5)

- [`AR.6` Provide the context needed to interpret the claim](#ar6)

- [`AR.7` Make claim qualifiers explicit and maintainable](#ar7)

- [`AR.8` Do not use rationale as hidden support](#ar8)

- [`AR.9` Match each rationale to the element or inference it explains](#ar9)



### EV. Evidence guidance



- [`EV.1` Make the evidence-support path explicit for every claim](#ev1)

- [`EV.2` Use evidence types that can be independently reviewed](#ev2)

- [`EV.3` Claim the fact supported by the evidence, not the document](#ev3)

- [`EV.4` Cite precise evidence locations; avoid annex dumping](#ev4)

- [`EV.5` Make the basis for evidence sufficiency explicit](#ev5)

- [`EV.6` Explain how the evidence supports or refutes the claim](#ev6)

- [`EV.7` Keep evidence controlled: owner, version, date, status, repository](#ev7)

- [`EV.8` Cite fixed evidence, not live mutable content](#ev8)

- [`EV.9` Do not argue directly from undocumented system knowledge](#ev9)

- [`EV.10` Name and locate the evidence; do not restate it](#ev10)



### SU. Sufficiency, uncertainty, and pitfall guidance



- [`SU.1` Identify and address plausible challenges to claims, reasoning, and evidence](#su1)

- [`SU.2` Make assumptions explicit and justify why they are reasonable](#su2)

- [`SU.3` Do not rely on uncorroborated expert judgment alone](#su3)

- [`SU.4` Monitor claims that cannot be fully supported at design time](#su4)

- [`SU.5` Do not reuse safety credit from another context without showing it still applies](#su5)

- [`SU.6` Do not dismiss operational feedback because it is non-reproducible or non-injury](#su6)

- [`SU.7` Do not argue low risk from operational experience or unvalidated simulation alone](#su7)

- [`SU.8` Do not assume human data or human-designed tests cover autonomy-specific failures](#su8)

- [`SU.10` Keep assumptions bounded, specific, and monitorable](#su10)

- [`SU.11` Make plausible reviewer challenges explicit and resolve them](#su11)



### LF. Logical fallacy guidance


These guideline entries identify reasoning errors that weaken safety arguments. They are intended to support the development and review of safety cases by helping authors and reviewers examine whether claims, strategies, and evidence are argued soundly.



- [`LF.1` Avoid circular reasoning](#lf1)

- [`LF.2` Avoid irrelevant premises](#lf2)

- [`LF.3` Avoid arguing from ignorance](#lf3)

- [`LF.4` Avoid unjustified comparison or unjustified distinction](#lf4)

- [`LF.5` Avoid sample-size and representativeness fallacies](#lf5)

- [`LF.6` Avoid pseudo-precision](#lf6)

- [`LF.7` Avoid cherry-picking and ignoring counter-evidence](#lf7)



### RD. Rhetorical device guidance


These guideline entries identify presentation choices that affect how safety arguments are understood and reviewed. They help distinguish between wording that improves clarity and wording that increases confidence without increasing support.



- [`RD.1` Use explicit signposting of argument element roles](#rd1)

- [`RD.2` Use qualified confidence language](#rd2)

- [`RD.3` Keep known limitations visible where the claim is read](#rd3)

- [`RD.4` Avoid promotional and inflated language](#rd4)

- [`RD.5` Avoid passive voice when it hides agency](#rd5)




</div>
<!-- END GENERATED: quick-index -->

<!-- BEGIN GENERATED: guidelines -->
## CL. Claim rules

<section class="rule" data-rule="CL.1" markdown="1">

<a id="cl1"></a>

### CL.1: Write each claim as a falsifiable proposition

<div class="statement" markdown="1">

**Guideline**

State each claim as a sentence that can in principle be shown true or false.

</div>

**Why**

A safety case is built from claims that can be challenged, supported, or refuted. Statements that are merely labels, headings, slogans, or references are poor safety claims.

**Review prompts**
- Could a reviewer tell what would make this claim false?
- Is this a proposition, or only a topic label?
- Is the claim understandable without extra interpretation?
- For a challenge element, does it state a specific way the target could fail, one that could be shown to hold or not?

**Example**

<div class="bad" markdown="1">

*Bad*

Brake monitor safety

</div>

<div class="problem" markdown="1">

*Problem*

This is a topic label, not a falsifiable proposition. A reviewer cannot tell what would have to be true or false to accept or reject it.

</div>

<div class="good" markdown="1">

*Good*

Brake monitor response time meets the defined acceptance criterion.

</div>

<div class="references" markdown="1">

**References**

ISO/IEC/IEEE 15026-2:2022, OMG SACM 2.3, CAE guidance, UL 4600 4.2.9; 5.2.3.1(a), GSN v3 1:2.3.2; 1:6.4.2; 1:6.4.4

</div>

</section>

<section class="rule alternate" data-rule="CL.2" markdown="1">

<a id="cl2"></a>

### CL.2: Put one main claim in one goal

<div class="statement" markdown="1">

**Guideline**

Do not bundle multiple distinct properties, conclusions, or obligations into one goal.

</div>

**Why**

Bundled claims hide missing decomposition, make evidence assignment unclear, and produce review findings that are hard to localize.

**Review prompts**
- Does the statement contain more than one property?
- Would different evidence sets be needed for different parts of the claim?
- Could one part of the statement be acceptable while another could fail?

**Example**

<div class="bad" markdown="1">

*Bad*

Planning software is safe and secure.

</div>

<div class="problem" markdown="1">

*Problem*

The claim bundles two distinct properties (safety and cybersecurity) that need different evidence and review treatment, hiding missing decomposition.

</div>

<div class="good" markdown="1">

*Good*

Planning software safety is acceptable.

And separately:

Planning software cybersecurity is acceptable.

</div>

<div class="references" markdown="1">

**References**

ISO/IEC/IEEE 15026-2:2022, OMG SACM 2.3, CAE guidance, UL 4600 5.2.3, GSN v3 1:2.3.2

</div>

</section>

<section class="rule" data-rule="CL.3" markdown="1">

<a id="cl3"></a>

### CL.3: Avoid the essay-in-the-box

<div class="statement" markdown="1">

**Guideline**

Do not pack argument structure, scope, decomposition topics, and caveats into a single claim. Keep the claim short, and express the rest through context, strategy, assumptions, and sub-claims.

</div>

**Why**

When a claim contains the whole story, reviewers cannot clearly see what is being claimed, what constrains the claim, and how the argument is intended to proceed. In GSN, that information should be visible in the structure, not hidden inside one sentence.

**Review prompts**
- Is the goal text trying to describe both the claim and its decomposition?
- Is scope that should be in context embedded in the claim text?
- Are included topics listed in the claim instead of being expressed as sub-claims?
- Would the argument become clearer if the parent claim were shortened and the included topics moved into strategy and child claims?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [EV.10](#ev10): Cite CL.3 when a claim packs in scope, reasoning or several topics. Cite EV.10 when it reproduces the work product, even in a short list.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

The product concept and system design, including faults, failures, interfaces, dependencies, degraded operation and transitions to safe states, are acceptably safe for operation within the defined ODD.

</div>

<div class="problem" markdown="1">

*Problem*

The claim packs scope, decomposition topics, and caveats into one sentence, hiding the argument structure that should be visible through context, strategy, and sub-claims.

</div>

<div class="good" markdown="1">

*Good*

Claim: Design safety is acceptable.
Context: Applies within the defined ODD.
Reasoning: Break the design safety claim into safety-relevant design topics.
Sub-claims:
- Fault handling safety is acceptable.
- Failure response safety is acceptable.
- Safety-relevant interfaces are acceptable.
- Safety-relevant dependencies are acceptable.
- Degraded operation safety is acceptable.
- Transitions to safe states are acceptable.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.2.3; 5.3.2.1(a), GSN v3 1:2.3.3

</div>

</section>

<section class="rule alternate" data-rule="CL.4" markdown="1">

<a id="cl4"></a>

### CL.4: Avoid ambiguity and overloaded wording

<div class="statement" markdown="1">

**Guideline**

Write claims so that their meaning is clear enough that competent reviewers are likely to understand them in the same way.

</div>

**Why**

Ambiguous claims undermine review, traceability, and evidence relevance. This guideline directly supports UL 4600’s requirement to avoid substantive ambiguity in claims and arguments.

**Review prompts**
- Could two competent reviewers understand the claim differently?
- Is the object of the claim clear?
- Is the property being claimed clear?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [CL.5](#cl5): Cite CL.5 when the problem is one evaluative or universal word left unbounded, such as safe, timely, or all. Cite CL.4 when the subject or the property of the claim could be read as different things altogether.
- [AR.4](#ar4): Cite AR.4 when the meaning is clear but the detail is wrong for the claim's level in the argument. Cite CL.4 when competent readers could take the claim to mean different things.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Software requirements development is acceptably safe.

</div>

<div class="problem" markdown="1">

*Problem*

Both the object (development activity vs. resulting requirements) and the property (safe vs. controlled) are ambiguous, so competent reviewers may interpret the claim differently.

</div>

<div class="good" markdown="1">

*Good*

The process used to develop software functional requirements satisfies the defined safety assurance criteria.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006, NPSA CAE Concepts, UL 4600 5.2.3; 5.2.3.1(d), GSN v3 2:5.4.1-2:5.4.3

</div>

</section>

<section class="rule" data-rule="CL.5" markdown="1">

<a id="cl5"></a>

### CL.5: Bound vague and universal qualifiers

<div class="statement" markdown="1">

**Guideline**

Do not leave broad evaluative terms or universal qualifiers unbounded. This includes terms such as safe, timely, effective, normal, robust, all, every, and never.

</div>

**Why**

Terms such as safe, timely, effective, normal, robust, all, every, and never can sound stronger or broader than the argument actually shows unless they are properly bounded.

**Review prompts**
- Is the term bounded by context, lower-level argument, or linked criteria?
- If safe is used, is it clear what safety judgment is being claimed at this level?
- Is the scope of all, every, or never explicitly defined?
- Would the claim remain reviewable if read on its own?
- In a context element, are terms such as normal, nominal, or typical conditions bounded by a definition?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [CL.4](#cl4): Cite CL.4 when the subject or the property of the claim could be read as different things altogether. Cite CL.5 when one evaluative or universal word is left unbounded.
- [RD.2](#rd2): Cite CL.5 when an evaluative or universal term, such as safe or all, is left without a bound. Cite RD.2 when the wording asserts more certainty than the support gives, such as completely, proven, guaranteed or no risk. One claim can have both.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

The monitor provides timely mitigation.

</div>

<div class="problem" markdown="1">

*Problem*

"Timely" is an unbounded evaluative qualifier; without a defined threshold or condition it cannot be reviewed consistently.

</div>

<div class="good" markdown="1">

*Good*

Upon detection of condition C4, the monitor initiates minimum risk maneuver entry within the defined threshold.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006, NPSA CAE Concepts, UL 4600 5.2.3; 5.2.3.1(d), GSN v3 2:5.5.1-2:5.6.1

</div>

</section>

<section class="rule alternate" data-rule="CL.6" markdown="1">

<a id="cl6"></a>

### CL.6: Do not mix different logical steps in one claim

<div class="statement" markdown="1">

**Guideline**

Do not combine identification, adequacy, implementation, validation, and sufficiency in one claim unless the claim is intentionally kept at a higher level and the need for later decomposition is explicit

</div>

**Why**

These are different claim types with different evidence and different review questions.

**Review prompts**
- Is this claim actually several claims chained together?
- Would different teams or documents support different parts?
- Should the branch be decomposed before evidence is attached?

**Example**

<div class="bad" markdown="1">

*Bad*

All identified hazards have been mitigated and validated.

</div>

<div class="problem" markdown="1">

*Problem*

The claim chains identification, implementation, and validation steps into one sentence; each step needs different evidence and a different review question.

</div>

<div class="good" markdown="1">

*Good*

Parent claim: Hazards are acceptably addressed.
Sub-claims:
- Hazards are identified.
- Defined mitigations are implemented.
- Validation evidence is sufficient.

</div>

<div class="references" markdown="1">

**References**

ISO/IEC/IEEE 15026-2:2022, OMG SACM 2.3, CAE guidance, UL 4600 5.2.3; 5.3.1; 5.3.2, GSN v3 1:2.3.2-1:2.3.3

</div>

</section>

## AR. Argument structure and decomposition rules

<section class="rule" data-rule="AR.1" markdown="1">

<a id="ar1"></a>

### AR.1: Let structure carry the argument

<div class="statement" markdown="1">

**Guideline**

Use the assurance case structure to make each element's role clear. Claims state propositions to be established; argument elements explain the reasoning, decomposition approach, or inference rule; context and assumptions define scope and dependencies when needed; and evidence elements identify the artefacts or observations used as support.

</div>

**Why**

When one assurance case element is used to do another element's job, the argument becomes harder to inspect, review, and challenge.

**Review prompts**
- Is a claim carrying reasoning that belongs in an argument, strategy, or warrant?
- Is local scope or meaning hidden inside the claim instead of being made explicit?
- Is a dependency or rationale hidden in claim or argument text?
- Is an evidence reference being used as if it were a claim?
- Is a justification being used as if it were support?
- Is a challenge element stating a challenge, rather than a note, a claim, or its own resolution?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.2](#ar2): Cite AR.1 when an element carries reasoning that belongs elsewhere. Cite AR.2 when the rule connecting the children to the parent is missing or unclear.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: We argue that functional design safety is acceptable by decomposing into autonomy hazard topics, given that the ISO 26262 functional design scope applies and the project requires ISO 26262 compliance, supported by the functional safety requirements, safety mechanisms, and interfaces being defined.

</div>

<div class="problem" markdown="1">

*Problem*

The single statement bundles claim, strategy, context, justification, and sub-claims; each element's role is hidden inside one sentence rather than carried by the structure.

</div>

<div class="good" markdown="1">

*Good*

Claim: Functional design safety is acceptable.
Reasoning: Break the claim down by autonomy hazard topic.
Scope: Functional design refers to the ISO 26262 functional design scope for the item.
Reason for including the claim: The project requires ISO 26262 compliance.
Sub-claims:
- Functional safety requirements are defined.
- Required safety mechanisms are defined.
- Safety-relevant interfaces are defined.

</div>

<div class="references" markdown="1">

**References**

OMG SACM 2.3, ONR, EASA guidance, NPSA CAE Concepts, UL 4600 5.2.3; 5.3.2.1(a), GSN v3 1:2.2.10-1:2.2.19; 1:2.3.2-1:2.3.6

</div>

</section>

<section class="rule alternate" data-rule="AR.2" markdown="1">

<a id="ar2"></a>

### AR.2: State the inference step explicitly

<div class="statement" markdown="1">

**Guideline**

State how the parent claim is being decomposed or argued; do not make the reviewer infer the decomposition rule from wording alone. No separate statement is needed where the claim, its sub-claims and the context that applies to them already show the rule and why the sub-claims are enough.

</div>

**Why**

A hidden reasoning step is a common source of argument gaps. A step that can be read from the claims themselves is not hidden. For example, a claim about each of two named hoists, supported by the same claim for each hoist, needs no strategy.

**Review prompts**
- For a claim with direct sub-claims, can a reviewer tell from the claim, its sub-claims and the context that applies to them how the claim is divided and why these sub-claims are enough? A missing strategy alone is not a finding. Review an existing strategy or argument separately.
- For a strategy or argument, does it explain why these children support this parent?
- Would another reviewer derive the same child-claim set?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.1](#ar1): Cite AR.1 when an element carries reasoning that belongs elsewhere. Cite AR.2 when the rule connecting the children to the parent is missing or unclear.
- [LF.1](#lf1): Cite LF.1 when the sub-claims restate the claim. Cite AR.2 when they are different claims and the rule connecting them to the parent is missing or unclear.
- [LF.2](#lf2): Cite LF.2 when a sub-claim concerns something other than what the claim asserts. Cite AR.2 when the sub-claims bear on the claim and the rule connecting them to it is missing or unclear.
- [EV.1](#ev1): Cite EV.1 when a part of the claim has no path to evidence. Cite AR.2 when a reviewer cannot tell how the claim is divided. A part left out of a clear division is EV.1 alone.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Perception, planning, control, timing, and interfaces are adequately addressed.

</div>

<div class="problem" markdown="1">

*Problem*

The decomposition rule is not stated; a reviewer cannot tell why these specific children were chosen or whether they together support the parent.

</div>

<div class="good" markdown="1">

*Good*

Claim: Autonomy function safety is acceptable.
Reasoning: Break the claim down by the autonomy function topics identified by UL 4600.
Reason for this breakdown: These topics match the autonomy-related topics that UL 4600 expects the safety case to address.
Sub-claims:
- ODD-related safety is acceptable.
- Sensing safety is acceptable.
- Perception safety is acceptable.
- Machine learning and AI technique safety is acceptable.
- Planning safety is acceptable.
- Prediction safety is acceptable.
- Trajectory and control safety is acceptable.
- Actuation safety is acceptable.
- Timing safety is acceptable.

</div>

<div class="references" markdown="1">

**References**

OMG SACM 2.3, ONR, EASA guidance, NPSA CAE Concepts, UL 4600 5.3.2.1(a); 5.3.2.1(a)(1), GSN v3 1:2.3.3, CAE guidance

</div>

</section>

<section class="rule" data-rule="AR.4" markdown="1">

<a id="ar4"></a>

### AR.4: Match claim precision to the level of the argument

<div class="statement" markdown="1">

**Guideline**

Keep upper-level claims short and stable; make evidence-facing claims precise enough to assess.

</div>

**Why**

Top-level claims need readability and stability. Lower-level claims need assessability.

**Review prompts**
- Is a high-level claim overloaded with low-level detail?
- Is a leaf claim too vague to assess against evidence?
- Could the claim stay short because linked criteria already make it objective?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [CL.4](#cl4): Cite CL.4 when competent readers could take the claim to mean different things, at any level. Cite AR.4 when the meaning is clear but the detail is wrong for where the claim sits, overloaded near the top or too vague to assess at a leaf.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Upper-level claim: Detection timing meets the defined acceptance criterion.

</div>

<div class="problem" markdown="1">

*Problem*

Using an evidence-facing precision at the top of the argument makes the upper level brittle and tied to specific measurements; upper-level claims should remain short and stable while leaf claims carry the precision needed to assess against evidence.

</div>

<div class="good" markdown="1">

*Good*

Upper level: Functional design safety is acceptable.
Lower level: Sensing-related hazards are identified.
Evidence-facing level: Detection timing meets the defined acceptance criterion.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.2.3; 5.4.2.1(b), GSN v3 Part 2 §2:2

</div>

</section>

<section class="rule alternate" data-rule="AR.5" markdown="1">

<a id="ar5"></a>

### AR.5: Keep scope and terminology consistent across decomposition

<div class="statement" markdown="1">

**Guideline**

Do not silently redefine the object, scope, or meaning of key terms as the argument decomposes.

</div>

**Why**

Silent redefinition can leave higher-level claims only partially supported while appearing complete.

**Review prompts**
- Does a key term mean the same thing at parent and sub-claim levels?
- Has scope narrowed without being stated?
- Is inherited context still valid at this level?
- Does a context element restate, redefine, or contradict context already given higher in the same branch?

**Example**

<div class="bad" markdown="1">

*Bad*

Parent claim: Software safety is acceptable.
Strategy: Argument by software component type.
Child claims:
- Application software safety is acceptable.
- Middleware software safety is acceptable.

</div>

<div class="problem" markdown="1">

*Problem*

The parent claim refers to all software, but the child claims silently narrow the scope to only part of the software. The branch appears complete while leaving other software out of scope without saying so.

</div>

<div class="good" markdown="1">

*Good*

Parent claim: Software safety is acceptable.
Context: Software in scope comprises application, middleware, platform, and driver layers.
Reasoning: Break the software safety claim down by software component type, covering all layers in scope.
Child claims:
- Application software safety is acceptable.
- Middleware software safety is acceptable.
- Platform software safety is acceptable.
- Driver software safety is acceptable.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.2.3, GSN v3 1:2.2.11; 2:5.5.3

</div>

</section>

<section class="rule" data-rule="AR.6" markdown="1">

<a id="ar6"></a>

### AR.6: Provide the context needed to interpret the claim

<div class="statement" markdown="1">

**Guideline**

Provide the context a reviewer needs to interpret the claim, that is, what its subject is, what it means, what scope it covers, and how its key terms are defined.

</div>

**Why**

This guideline is about whether the information needed to read the claim is present in the branch at all. In GSN, claims are asserted in a specified context. A claim that lacks essential context can look stronger than intended or become hard to review consistently because different readers may supply different meanings or boundaries. It is not about conditions the claim depends on being true, which are assumptions (SU.2), about limits of the support (RD.3), or about context that is present but written into the claim text (AR.7).

**Review prompts**
- What must the reviewer know to understand what this claim says?
- Are key terms defined where needed?
- Is the scope the claim covers explicit?
- Would two independent reviewers understand the claim in the same way?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.7](#ar7): Cite AR.7 when the context is present but carried inside the claim text. Cite AR.6 when it is missing from the branch altogether.
- [SU.2](#su2): Cite SU.2 when what is missing is a condition that must hold for the claim to be true. Cite AR.6 when it is information needed to understand what the claim means.
- [RD.3](#rd3): Cite RD.3 when what is missing is a known limit of the support or its coverage. Cite AR.6 when it is the subject, meaning, or scope of the claim itself.
- [RD.2](#rd2): Cite RD.2 when the wording claims more certainty than the support gives. Cite AR.6 when the branch states the claim's scope nowhere, neither in the claim nor in its context, however the claim is worded.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Perception performance is acceptable.

</div>

<div class="problem" markdown="1">

*Problem*

Perception performance is not defined, so different reviewers may understand different outputs, measures, or success conditions.

</div>

<div class="good" markdown="1">

*Good*

Claim: Perception performance is acceptable.
Definition: Perception performance refers to object detection, classification, and tracking performance as defined in Specification PER-01.

</div>

<div class="references" markdown="1">

**References**

OMG SACM 2.3, ONR, EASA guidance, NPSA CAE Concepts, UL 4600 5.2.3, GSN v3 1:2.2.10-1:2.2.11; 1:2.3.5

</div>

</section>

<section class="rule alternate" data-rule="AR.7" markdown="1">

<a id="ar7"></a>

### AR.7: Make claim qualifiers explicit and maintainable

<div class="statement" markdown="1">

**Guideline**

Do not hide scope, operating conditions, qualifiers, definitions, interface conditions, or dependency clauses in claim text in a way that obscures scope or support. Use separate context or assumption structures where available; otherwise make the qualifiers deliberate, clear, and consistently phrased.

</div>

**Why**

This guideline is about placement, clarity, and maintainability. A claim such as "X is acceptable in ODD-A during automated mode with valid localization" carries its scope and its dependencies in one sentence; the scope belongs in context and the dependencies in assumptions. Hidden qualifiers blur element roles, make scope and dependency changes harder to see, and often create claims that are difficult to review and maintain.

**Review prompts**
- Is this text making the claim itself, defining the claim's scope, or stating a dependency that must hold?
- Which words in this claim are qualifiers rather than the core assertion?
- Are the qualifiers clear enough for review, or would they be better represented as context or assumptions?
- Could the core claim remain stable if a configuration, interface condition, or dependency changed?
- Are dependencies explicit and traceable rather than hidden inside readable but overloaded claim text?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.6](#ar6): Cite AR.6 when the context is missing from the branch altogether. Cite AR.7 when it is present but written into the claim text.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Planner safety is acceptable with valid localization and nominal interface timing.

</div>

<div class="problem" markdown="1">

*Problem*

Qualifiers ("with valid localization", "nominal interface timing") are buried in the claim text, blurring the role of each element and making scope and dependency changes harder to see.

</div>

<div class="good" markdown="1">

*Good*

Claim: Planner safety is acceptable.
Definition: Planner refers to the motion planning function defined in architecture element PLN-01.
Dependencies:
- Valid localization is available.
- Nominal interface timing conditions apply.

</div>

<div class="references" markdown="1">

**References**

OMG SACM 2.3, ONR, EASA guidance, NPSA CAE Concepts, UL 4600 5.2.3; 5.3.2.1(a); 5.4.1.3(a)(11), GSN v3 1:2.2.10-1:2.2.18, CAE guidance

</div>

</section>

<section class="rule" data-rule="AR.8" markdown="1">

<a id="ar8"></a>

### AR.8: Do not use rationale as hidden support

<div class="statement" markdown="1">

**Guideline**

Use rationale, warrant, or justification text to explain why a wording, boundary, decomposition, or inference choice is acceptable; do not use it as the proof that a claim is true.

</div>

**Why**

Rationale can explain local reasoning choices, but it cannot replace sub-claims, evidence, or a clear argument linking evidence to the claim. Treating rationale as support hides missing reasoning, missing evidence, or unsupported assumptions.

**Review prompts**
- Is the rationale explaining a local choice, or trying to carry evidential weight?
- If the rationale were removed, would the real support for the claim still remain?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Brake hazards are adequately addressed.
Rationale: The verification campaign passed all planned brake fault tests.

</div>

<div class="problem" markdown="1">

*Problem*

The rationale is being used as proof. The test results should be cited as evidence and linked to the claim through clear sub-claims or reasoning.

</div>

<div class="good" markdown="1">

*Good*

Claim: Brake hazards are adequately addressed.
Sub-claims:
- Brake hazards are identified.
- Mitigations for identified brake hazards are implemented.
- Mitigation effectiveness is verified.
Evidence: Brake hazard verification report BVR-09.
Rationale for grouping: Hazards are grouped by actuator path because that grouping matches the mitigation architecture.

</div>

<div class="references" markdown="1">

**References**

OMG SACM 2.3, ONR, EASA guidance, NPSA CAE Concepts, UL 4600 5.2.3; 5.3.2.1(a), GSN v3 1:2.2.14; 1:2.3.6

</div>

</section>

<section class="rule alternate" data-rule="AR.9" markdown="1">

<a id="ar9"></a>

### AR.9: Match each rationale to the element or inference it explains

<div class="statement" markdown="1">

**Guideline**

Any rationale, warrant, or justification shall address the exact claim, argument, or inference step to which it is attached and shall not explain a different issue elsewhere in the branch.

</div>

**Why**

Misaligned rationale creates false confidence and often reveals that the real concern is missing context, missing decomposition, missing evidence, or an unstated inference rule.

**Review prompts**
- Does the rationale explain why this exact claim formulation, decomposition, or inference is acceptable?
- Is it local, or is it trying to justify the whole branch?
- Could the same text be pasted onto many different elements without change?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Sensor faults are adequately addressed.
Rationale: The item is intended for highway use.

</div>

<div class="problem" markdown="1">

*Problem*

The rationale does not explain why this exact claim, breakdown, or reasoning step is acceptable; "intended for highway use" is scope information that belongs elsewhere and could be pasted onto many unrelated elements.

</div>

<div class="good" markdown="1">

*Good*

Claim: Sensor faults are adequately addressed.
Scope: Applies to the highway operational design domain.
Local rationale: Sensor faults are grouped by detection mechanism because the mitigation set is organized along the same lines.

</div>

<div class="references" markdown="1">

**References**

OMG SACM 2.3, ONR, EASA guidance, NPSA CAE Concepts, UL 4600 5.2.3, GSN v3 1:2.2.14-1:2.2.19

</div>

</section>

## EV. Evidence rules

<section class="rule" data-rule="EV.1" markdown="1">

<a id="ev1"></a>

### EV.1: Make the evidence-support path explicit for every claim

<div class="statement" markdown="1">

**Guideline**

Show, for each claim, the evidence path that supports it, either directly or through stated sub-claims and intermediate arguments.

</div>

**Why**

A safety case without traceability cannot be effectively reviewed or maintained.

**Review prompts**
- Can the reviewer identify the intended evidence path without having to infer it?
- Is it clear which evidence path ultimately supports this claim?
- Would two reviewers follow the same trace to the same evidence?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [EV.4](#ev4): Cite EV.1 when the support path is missing or unclear. Cite EV.4 when the path reaches the intended report but the relevant material within it is hard to locate.
- [AR.2](#ar2): Cite EV.1 when a part of the claim has no path to evidence. Cite AR.2 when a reviewer cannot tell how the claim is divided. A part left out of a clear division is EV.1 alone.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Detection timing is acceptable.

</div>

<div class="problem" markdown="1">

*Problem*

The claim has no supporting links and is not marked undeveloped. A reviewer has no path to evidence for the timing claim.

</div>

<div class="good" markdown="1">

*Good*

Claim: Detection timing is acceptable.
Sub-claim: Detection latency meets acceptance criterion AC-DET-07 for scenarios S1-S12.
Solution: System validation report SVR-04, section 6.3, table 12 (scenarios S1-S12).

</div>

<div class="references" markdown="1">

**References**

ONR, UNECE ADS safety case clauses, UL 4600 5.4.1.1(a); 5.4.1.6.1, GSN v3 2:3.7.3

</div>

</section>

<section class="rule alternate" data-rule="EV.2" markdown="1">

<a id="ev2"></a>

### EV.2: Use evidence types that can be independently reviewed

<div class="statement" markdown="1">

**Guideline**

Do not use evidence unless its artifact type is defined for safety case use and the artifact meets the criteria required for that type, so that it can be reviewed and assessed consistently.

</div>

**Why**

A reviewer should be able to recognize what kind of evidence is being used, what makes it acceptable for this purpose, and how it should be interpreted. If an artifact is not an approved evidence type, or does not meet the criteria required for that type, it becomes difficult to review consistently and easy to misuse in a safety argument.

**Review prompts**
- Is the evidence type clearly defined?
- Is the expected structure or content of the artifact defined?
- Is it clear how the artifact is to be interpreted?
- Is there a defined basis for reviewing, validating, or accepting this evidence type?
- Could an independent reviewer examine the artifact consistently without relying on undocumented local knowledge?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Perception validation evidence is sufficient for this claim.
Evidence: Engineer working file WF-27.

</div>

<div class="problem" markdown="1">

*Problem*

WF-27 is an engineer working file, not an approved evidence type for this claim. The reviewer cannot tell how to assess it.

</div>

<div class="good" markdown="1">

*Good*

Claim: Perception validation evidence is sufficient for this claim.
Evidence: Perception validation report PVR-08, rev B.
Evidence type: A validation report is an approved evidence type for this kind of claim.
Evidence basis: PVR-08 meets the defined criteria for that evidence type.

</div>

<div class="references" markdown="1">

**References**

Weaver et al., Hawkins et al., CAE Concepts / Building Blocks, UL 4600 5.2.2; 5.2.2.1(a)-(b)

</div>

</section>

<section class="rule" data-rule="EV.3" markdown="1">

<a id="ev3"></a>

### EV.3: Claim the fact supported by the evidence, not the document

<div class="statement" markdown="1">

**Guideline**

Write the claim as the fact or property being supported; do not make the goal say that a report, analysis, or test proves the safety conclusion.

</div>

**Why**

Evidence usually supports a specific fact or bounded property, not the whole safety conclusion by itself.

**Review prompts**
- Is the goal naming a document instead of a supported property?
- Is the evidential link too large for the cited artifact?
- Would the claim remain meaningful if the artifact name changed?

**Example**

<div class="bad" markdown="1">

*Bad*

TR-21 proves the braking controller is safe.

</div>

<div class="problem" markdown="1">

*Problem*

A test report supports a specific bounded property, not a whole safety conclusion; making the document the subject of the claim overreaches what the cited artifact can show.

</div>

<div class="good" markdown="1">

*Good*

Braking controller stopping distance meets acceptance criterion AC-BRK-04.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.4.2.1(c)(1), GSN v3 1:2.3.4; 2:3.7.3

</div>

</section>

<section class="rule alternate" data-rule="EV.4" markdown="1">

<a id="ev4"></a>

### EV.4: Cite precise evidence locations; avoid annex dumping

<div class="statement" markdown="1">

**Guideline**

Reference the exact section, figure, table, dataset, or artifact portion that supports the claim when practical.

</div>

**Why**

Broad references to whole reports create the illusion of support without making the evidential link easy to review.

**Review prompts**
- Could a reviewer find the relevant support quickly?
- Is the cited location precise enough?
- Is the reference proportionate to the actual support being used?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [EV.1](#ev1): Cite EV.1 when the support path is missing or unclear. Cite EV.4 when the path reaches the intended report but the relevant material within it is hard to locate.
- [EV.10](#ev10): Cite EV.4 when the reader cannot locate the support within the artifact. Cite EV.10 when the element reproduces work product detail, even if it gives a precise location.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

See validation report.

</div>

<div class="problem" markdown="1">

*Problem*

A whole-report citation creates the appearance of support without making the evidential link easy to review; the reviewer cannot find the relevant material quickly.

</div>

<div class="good" markdown="1">

*Good*

See validation report VR-04, section 6.3, table 12, scenarios S14-S21.

</div>

<div class="references" markdown="1">

**References**

ONR, UNECE ADS safety case clauses, UL 4600 5.4.1.1(a); 5.4.2.1(c)(1), GSN v3 2:3.7.4

</div>

</section>

<section class="rule" data-rule="EV.5" markdown="1">

<a id="ev5"></a>

### EV.5: Make the basis for evidence sufficiency explicit

<div class="statement" markdown="1">

**Guideline**

When a claim is supported by evidence, make clear what makes that evidence sufficient for that claim.

</div>

**Why**

A reviewer should not have to guess why a cited test, analysis, dataset, or review record is enough. The argument should make the sufficiency basis visible, such as relevant scope, configuration, scenario coverage, thresholds, acceptance conditions, and known limitations. Whether a basis is stated can be seen in the argument itself, so this guideline can be assessed without any evidence basis data; whether a stated basis is actually adequate is judged under LF.5, SU.7, and SU.8.

**Review prompts**
- What makes this evidence enough for this claim?
- Is the required scope, configuration, scenario set, or operating condition clear?
- Is any threshold, pass criterion, or completeness expectation stated?
- Are known limitations or uncovered conditions explicit?
- Is the branch showing only that the evidence is relevant, or also that it is enough?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [LF.5](#lf5): Cite LF.5 when the argument states what makes its evidence sufficient, or the evidence shows it, and the sample is too small or unrepresentative for the claim. Cite EV.5 when the argument does not state a sufficiency basis at all.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Perception performance is acceptable.
Evidence: Perception validation report PVR-08.

</div>

<div class="problem" markdown="1">

*Problem*

The report is cited, but the argument does not state what coverage, thresholds, configurations, or limitations make that report sufficient for this claim.

</div>

<div class="good" markdown="1">

*Good*

Claim: Perception performance is acceptable for ODD-A daytime operation.
Evidence: Perception validation report PVR-08.
Context: Applies to software build SB-14 and sensor configuration C3.
Justification: Sufficiency is based on scenario coverage SC-21, acceptance thresholds AC-PER-04 to AC-PER-07, and the stated exclusion of dense fog conditions.

</div>

<div class="references" markdown="1">

**References**

Weaver et al., Hawkins et al., CAE Concepts / Building Blocks, UL 4600 5.4.2.1(b)-(c); 5.3.2.1(a)(1)

</div>

</section>

<section class="rule alternate" data-rule="EV.6" markdown="1">

<a id="ev6"></a>

### EV.6: Explain how the evidence supports or refutes the claim

<div class="statement" markdown="1">

**Guideline**

Ensure the inferential link between claim and evidence is explicitly documented and reviewable. The documentation shall explain how the cited evidence supports the claim, and where relevant how it reveals limitations or possible refutation.

</div>

**Why**

Evidence does not speak for itself. The safety case or linked assessment record must explain why the evidence bears on the claim.

**Review prompts**
- Is it explicit why this evidence matters for this claim?
- Is the inferential link documented in a reviewable form?
- Does the documentation explain only support, or also limitations and possible refutation?
- Has confirmation bias been considered?
- For evidence that challenges an element directly, is it clear what the evidence shows against that element?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Detection timing meets acceptance criterion AC-DET-07.
Solution: Timing test report TR-18, section 5.2.

</div>

<div class="problem" markdown="1">

*Problem*

The evidence is linked, but the reason it supports the claim is not explicitly documented anywhere reviewable; relevance, coverage, and limitations remain implicit.

</div>

<div class="good" markdown="1">

*Good*

Claim: Detection timing meets acceptance criterion AC-DET-07.
Solution: Timing test report TR-18, section 5.2.
Inferential explanation: TR-18 shows measured detection latency below AC-DET-07 for scenarios S1-S12 in configuration C4. This supports the claim for that scenario set and configuration. Degraded sensor mode D3 is not covered and remains outside the supported scope.

</div>

<div class="references" markdown="1">

**References**

Weaver et al., Hawkins et al., CAE Concepts / Building Blocks, GSN v3 1:6.4.3-1:6.4.4, UL 4600 5.4.2.1(c)(1)-(2)

</div>

</section>

<section class="rule" data-rule="EV.7" markdown="1">

<a id="ev7"></a>

### EV.7: Keep evidence controlled: owner, version, date, status, repository

<div class="statement" markdown="1">

**Guideline**

Identify the owner, date, status and stable retrieval location of controlled evidence. Name the cited revision or, for a live source, specify how each change triggers reassessment of the affected claims. EV.8 separately requires the reviewed content to remain retrievable.

</div>

**Why**

Uncontrolled or mutable evidence is hard to verify, maintain, and re-assess. If a cited artifact can change after review, the argument may silently lose validity while still appearing supported.

**Review prompts**
- Who owns the evidence? If the pre-check is clear, can you still identify the owner from the citation or linked controls?
- Which revision is cited, or how are changes to a live source controlled?
- Is the evidence retrieved from a controlled location?
- If the citation follows a changing source, does each edit explicitly trigger reassessment of the affected claims?
- Is its status clear, for example draft, in review, approved, or released?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [EV.8](#ev8): Cite EV.7 for missing control information or unmanaged changes. Cite EV.8 when the reviewed content cannot be retrieved again. A controlled page with reassessment on every edit but no retained history fails EV.8 alone.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Evidence: Test summary on team wiki.

</div>

<div class="problem" markdown="1">

*Problem*

The cited source has no fixed revision, no clear approval state, and no stable retrieval point for future review; the argument may silently lose validity if the page changes.

</div>

<div class="good" markdown="1">

*Good*

Evidence: Test summary TSR-11, rev D, approved 2026-03-14, owner Safety Validation Team, stored in the controlled evidence repository.

</div>

<div class="references" markdown="1">

**References**

RA 1205, ONR, AVSC CSE 3.8; 6.1; Table 2, UL 4600 5.2.2; 5.4.2.1(b)

</div>

</section>

<section class="rule alternate" data-rule="EV.8" markdown="1">

<a id="ev8"></a>

### EV.8: Cite fixed evidence, not live mutable content

<div class="statement" markdown="1">

**Guideline**

Do not cite live mutable content as evidence unless the cited state is fixed, versioned, archived, or otherwise controlled so that the reviewed argument always refers to the same content.

</div>

**Why**

Reassessment checks whether a claim still holds after a change. Future reviewers also need the content that supported the original decision. A trigger alone cannot recover an overwritten page.

**Review prompts**
- Could this cited content change without the safety case being updated?
- Is the cited state fixed, versioned, or archived?
- Can a future reviewer retrieve the exact same content that was reviewed?
- After an edit and reassessment, can the reviewer still follow the original citation to the earlier content?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [EV.7](#ev7): Cite EV.7 for missing control information or unmanaged changes. Cite EV.8 when the reviewed content cannot be retrieved again. A controlled page with reassessment on every edit but no retained history fails EV.8 alone.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

See braking verification page in Confluence.

</div>

<div class="problem" markdown="1">

*Problem*

The cited page is mutable; future reviewers cannot retrieve the same content that was originally reviewed, which breaks reproducibility and configuration control.

</div>

<div class="good" markdown="1">

*Good*

See Braking Verification Plan BVP-04, rev C, approved 2026-03-11.

Or, equivalently: See archived snapshot of Confluence page CP-118, version 17, captured 2026-03-11.

</div>

<div class="references" markdown="1">

**References**

RA 1205, ONR, AVSC CSE 3.8; 6.1; Table 2, UL 4600 5.1.1.1(b)-(c); 5.2.2; 5.4.1.1(a)

</div>

</section>

<section class="rule" data-rule="EV.9" markdown="1">

<a id="ev9"></a>

### EV.9: Do not argue directly from undocumented system knowledge

<div class="statement" markdown="1">

**Guideline**

Do not support claims by relying on undocumented engineering knowledge, design understanding, or verbal explanation. Claims about system behavior, design, interfaces, mitigations, or operating limits should be grounded in controlled documentation or other identified evidence.

</div>

**Why**

A safety case should argue from reviewable evidence, not from what engineers happen to know. When system knowledge is written directly into the safety case without a supporting source, the argument becomes hard to verify, hard to maintain, and difficult to assess for completeness. It also becomes unclear whether the claim is supported by an approved design basis or only by current team understanding.

**Review prompts**
- Is this claim supported by controlled documentation or other identified evidence?
- Is the safety case describing how the system works instead of arguing from documented sources?
- Would the claim still be supportable if the original engineer were unavailable?
- Should this material be moved to a specification, design description, interface definition, hazard analysis, or other work product and then cited as evidence?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Unsafe torque requests are prevented during degraded localization.
The safety case includes a free-text explanation of the controller behavior, but the relevant design basis is not identified through context and no supporting artifacts are linked.

</div>

<div class="problem" markdown="1">

*Problem*

The claim relies on undocumented system knowledge instead of controlled artifacts.

</div>

<div class="good" markdown="1">

*Good*

Claim: Unsafe torque requests are prevented during degraded localization.
Design basis: Braking control design specification BCS-02, degraded-mode requirements DMR-04, and interface definition IFD-07.
Evidence: Verification report VFR-11 shows that the specified behavior is implemented and verified.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.1.1.2(e); 5.3.2.1(a)(2); 5.7.1.6.1, GSN v3 2:3.7.3, CAE guidance

</div>

</section>

<section class="rule alternate" data-rule="EV.10" markdown="1">

<a id="ev10"></a>

### EV.10: Name and locate the evidence; do not restate it

<div class="statement" markdown="1">

**Guideline**

Keep each element at the level of the argument. A claim states what is true, a strategy states how the claim is broken down, and an evidence element names its work product and where it is. Counts, file lists, requirement identifiers, and mechanisms stay in the work product, where a reader who needs them goes.

</div>

**Why**

An element that carries its work product's content is hard to read and to review. The detail then exists twice and goes stale when the work product changes, and the reader has to find the argument among the numbers. A precise location is what lets a reader check the detail (EV.4), not more text in the node. Detail a reader needs to read a claim correctly, such as a known limitation, belongs where the claim is read (RD.3), not in the evidence element.

**Review prompts**
- Does the element restate its work product's content, such as counts, file lists, several requirement identifiers, or mechanisms, instead of naming and locating it?
- Could the detail be removed from the element without changing what the argument says?
- Would a precise location in the work product serve the reader better than the detail in the element?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [EV.4](#ev4): Cite EV.4 when the element does not say where in the work product the support is. Cite EV.10 when the element carries the work product's content; a precise location is the remedy for both, more text is the remedy for neither.
- [RD.3](#rd3): Cite RD.3 when a known limitation of the support is not visible where the claim is read. A limitation stays visible even when it is a number; EV.10 is about detail the argument does not need.
- [CL.3](#cl3): Cite CL.3 when a claim is too long because it packs scope, reasoning, or several topics into one statement. Cite EV.10 when an element carries the content of its work product, whatever its length.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

W3C XML Conformance Test Suite 20130923 in CI: each of the 1,017 selected not-well-formed cases of XML 1.0 (fifth edition) and Namespaces 1.0 is refused without a panic; 484 are excluded by name: 309 for earlier editions only, 172 for XML 1.1 or Namespaces 1.1, and 3 Namespaces 1.0 cases, each with its reason (LIB-SEC-006, crates/sacm/tests/w3c_xml_conformance.rs). Hostile input that ends in a refusal, for G6.

</div>

<div class="problem" markdown="1">

*Problem*

The evidence element restates its test suite's selection, exclusions and counts. At the level of the argument it says that every selected not-well-formed case is refused; the selection and the exclusions are in the test file, where a reader who needs them goes, and the copy in the element goes stale when the suite changes.

</div>

<div class="good" markdown="1">

*Good*

W3C XML conformance tests: every selected not-well-formed case is refused (crates/sacm/tests/w3c_xml_conformance.rs).

</div>

<div class="references" markdown="1">

**References**

GSN v3, Hawkins et al.

</div>

</section>

## SU. Sufficiency, uncertainty, and pitfall rules

<section class="rule" data-rule="SU.1" markdown="1">

<a id="su1"></a>

### SU.1: Identify and address plausible challenges to claims, reasoning, and evidence

<div class="statement" markdown="1">

**Guideline**

Where a reviewer could reasonably question whether a claim, reasoning step, evidence item, assumption, or stated scope is valid, complete, applicable, or sufficiently reliable, make that challenge explicit and address it where needed.

</div>

**Why**

A credible safety case should not only present supporting material. It should also make important doubts visible and show how they are handled. This fits well with GSN-style review, where challenge is used to test whether a claim, inference, or supporting material still stands when subjected to scrutiny.

**Review prompts**
- What could invalidate this claim or reasoning step?
- What assumptions, confounders, uncertainties, or biases are relevant here?
- Could this evidence be incomplete, misleading, or outside the supported scope?
- Is the challenge really against the claim, the reasoning, the evidence, an assumption, or the stated scope?
- Are important doubts visible in the argument, or left unstated?
- For an assumption, context, or justification, could it fail to hold, be wrong or too narrow for the claim it qualifies, or, though true, not be a reason for what it justifies?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [SU.11](#su11): Cite SU.11 when a challenge has already been raised, in review or as a challenge element, and is not carried to a visible resolution. Cite SU.1 when a plausible doubt about the claim, reasoning, or evidence has not been raised in the argument at all.
- [RD.3](#rd3): Cite RD.3 when the text says what is excluded, not covered or unresolved and the claim hides it. Cite SU.1 for a distinct overlooked challenge. A narrower test range alone gives no SU.1 finding.
- [LF.5](#lf5): Cite LF.5 when the claim generalizes beyond the reported test conditions. Cite SU.1 only for a distinct overlooked challenge.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Hazard analysis is complete for the defined ODD.
Evidence: Hazard analysis report HAR-03.

</div>

<div class="problem" markdown="1">

*Problem*

A reviewer could reasonably ask whether the analysis covered scenarios introduced after the most recent ODD revision, whether the chosen method has known coverage limits for emergent multi-actor interactions, and whether the ODD assumptions still hold. None of these challenges are visible in the argument.

</div>

<div class="good" markdown="1">

*Good*

Claim: Hazard analysis is complete for the defined ODD.
Evidence: Hazard analysis report HAR-03.
Challenge: The analysis may not cover scenarios introduced after the most recent ODD revision.
Response: Change-impact review CIR-12 confirms newly added scenarios were re-examined.
Challenge: The chosen method has known coverage limits for emergent multi-actor interactions.
Response: Supplementary scenario-based analysis SBA-04 addresses that gap.

</div>

<div class="references" markdown="1">

**References**

CAE Review and Challenge, CAE Defeaters, RA 1205, UL 4600 5.3.2.2(a); 5.4.2.2(b), GSN v3

</div>

</section>

<section class="rule alternate" data-rule="SU.2" markdown="1">

<a id="su2"></a>

### SU.2: Make assumptions explicit and justify why they are reasonable

<div class="statement" markdown="1">

**Guideline**

Do not rely on hidden assumptions. When a claim or reasoning step depends on a condition that must hold, state it explicitly at the point where it constrains the argument, explain why it is reasonable, and ensure it is monitored or otherwise controlled where needed. If the condition should be shown rather than assumed, argue it as a sub-claim instead.

</div>

**Why**

Unstated or weakly founded assumptions are a common cause of later argument invalidation. That aligns well with UL 4600’s treatment of assumptions and lifecycle monitoring. Stating an assumption where it constrains the argument, not only where it was first discovered, lets a reviewer see what each branch depends on. GSN also treats assumptions as a distinct element type, so checking whether something is really an assumption is appropriate.

**Review prompts**
- What must be true for this branch to hold?
- Is each dependency stated at the claim or reasoning step it constrains, rather than only elsewhere in the case?
- Why is this assumption reasonable, and how would we know if it became false?
- Is this really an assumption, or should it instead be represented as context, a claim, or evidence?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.6](#ar6): Cite AR.6 when what is missing is information needed to understand what the claim means. Cite SU.2 when it is a condition that must hold for the claim to be true.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Localization accuracy is acceptable within the defined ODD.
Hidden assumption (not stated): Map data used at runtime is current.

</div>

<div class="problem" markdown="1">

*Problem*

A reviewer cannot judge whether the assumption is reasonable, whether it is monitored, or what would invalidate it. If the assumption fails, the affected claim may silently lose support.

</div>

<div class="good" markdown="1">

*Good*

Claim: Localization accuracy is acceptable within the defined ODD.
Assumption: Map data used at runtime is no more than 7 days out of date.
Justification: Map update process MAP-PROC-02 enforces a 7-day refresh cycle and is monitored by KPI MAP-KPI-01.
Re-assessment trigger: Sustained KPI breach or change to the map update process.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.4.1.3(a)(11); 5.4.2.2(a)(3); 5.4.1.6.2, GSN v3 0:4.6; 1:2.2.12; 1:2.2.17

</div>

</section>

<section class="rule" data-rule="SU.3" markdown="1">

<a id="su3"></a>

### SU.3: Do not rely on uncorroborated expert judgment alone

<div class="statement" markdown="1">

**Guideline**

Do not rely on expert judgment alone unless its basis, limits, and corroborating support are stated, or the residual uncertainty is monitored over the lifecycle where appropriate.

</div>

**Why**

Expert opinion may be useful, but unsupported opinion is weak support and can easily outstate what is actually known.

**Review prompts**
- Is the opinion supported by data, literature, documented analysis, or another explicit technical basis?
- Is the context of applicability clear and argued?
- If the opinion remains weakly supported, is lifecycle monitoring in place where needed?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Residual risk is acceptable.
Evidence: Safety review board statement that residual risk is considered acceptable.

</div>

<div class="problem" markdown="1">

*Problem*

Expert judgment is being used as the sole basis for the claim, with no analysis, data, or independent corroboration that a reviewer can examine.

</div>

<div class="good" markdown="1">

*Good*

Claim: Residual risk is acceptable.
Evidence:
- Quantitative risk analysis QRA-09 showing residual risk below the defined threshold.
- Operational data summary ODS-03 covering 18 months of comparable exposure with no injury-class events.
Expert review: Safety review board record SRB-2026-04 confirming the analysis method, inputs, and conclusion are consistent with established practice.
Note: Expert review is corroborating, not substituting for, the underlying analysis and data.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.4.2.2(a)(1); 5.4.2.6.3, AVSC CSE 6.1-6.3

</div>

</section>

<section class="rule alternate" data-rule="SU.4" markdown="1">

<a id="su4"></a>

### SU.4: Monitor claims that cannot be fully supported at design time

<div class="statement" markdown="1">

**Guideline**

When a claim asserts something only operation can confirm, such as a rate, a rarity, or behaviour over the service life that no design-time test can reproduce, and its support is design-time evidence, state the uncertainty that remains and define lifecycle monitoring and re-assessment triggers that can confirm or challenge the claim during operation.

</div>

**Why**

Some claims depend partly on assumptions, limited evidence, or expected field behavior. The recognisable shape is a claim about operational frequency, exposure, or service-life behaviour that no design-time test can reproduce, whose evidence is analysis, test, or simulation done before operation. Where ageing or life testing could reproduce the service-life behaviour, more design-time evidence can close the gap, and that is LF.5. In such cases, the safety case should not hide the remaining uncertainty. It should explain it and define how operation will provide feedback.

**Review prompts**
- Does the claim state a rate, a rarity, or behaviour over a service life that only operation can confirm, because no design-time test, such as accelerated ageing or life testing, can reproduce it?
- What part of this claim is not fully supported at design time?
- Can that remaining uncertainty only be reduced through operational or field data?
- Is lifecycle monitoring defined for that uncertainty?
- Are reassessment triggers identified?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [LF.5](#lf5): Cite LF.5 when more or better design-time evidence could close the gap between the claim and its data. Cite SU.4 when only operational experience can close it, so the claim needs monitoring and re-assessment triggers.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Unexpected roadside object class X is sufficiently rare that residual risk is acceptable.
Evidence: Design-time analysis suggesting object class X is rare.
Justification: The design-time rarity assumption is treated as fully proven; no operational follow-up is defined.

</div>

<div class="problem" markdown="1">

*Problem*

The available data does not fully establish the operational frequency of object class X, but the remaining uncertainty is not made explicit and no lifecycle monitoring is defined to confirm or challenge the claim during operation.

</div>

<div class="good" markdown="1">

*Good*

Claim: Unexpected roadside object class X is sufficiently rare that residual risk is acceptable.
Acknowledged uncertainty: The rarity assumption is not fully confirmed at design time.
Field monitoring: Occurrence of roadside object class X is monitored in operation.
Reassessment trigger: Observed frequency or associated incidents exceed threshold T.

</div>

<div class="references" markdown="1">

**References**

ISO 21448:2022 12.3-12.4; 13.1-13.4, UL 4600 5.4.2.2(a); 5.4.2.3(c)

</div>

</section>

<section class="rule" data-rule="SU.5" markdown="1">

<a id="su5"></a>

### SU.5: Do not reuse safety credit from another context without showing it still applies

<div class="statement" markdown="1">

**Guideline**

Do not rely on safety credit from proven-in-use technology, legacy technology, COTS, prior assessments, standard conformance, or prior practice unless you show that the original context is sufficiently comparable to the current one.

</div>

**Why**

Safety confidence gained in one context does not automatically remain valid in another. Differences in operating environment, purpose, interfaces, duty cycle, autonomy role, or assumptions can invalidate the reuse.

**Review prompts**
- What safety confidence, evidence, or assessment result is being reused from another context?
- Is the original operating context sufficiently comparable to the current one?
- Have differences in purpose, environment, interfaces, or assumptions been identified?
- Have the limitations of the original assessment been stated?

**Example**

<div class="bad" markdown="1">

*Bad*

This camera is proven in use and is therefore acceptable for autonomous truck operation.

</div>

<div class="problem" markdown="1">

*Problem*

The claim takes safety credit from another context (passenger vehicle ADAS use) without showing that the original application, operating conditions, interfaces, and safety role are sufficiently comparable to autonomous heavy truck operation.

</div>

<div class="good" markdown="1">

*Good*

Claim: Reuse of camera safety credit is justified for the current application.
Context:
- Original application: conventional passenger vehicle ADAS use.
- Current application: autonomous heavy truck operation.
Justification: Safety credit may only be reused if the original and current contexts are shown to be sufficiently comparable in the aspects that matter to safety.
Sub-claims:
- The original and current operating environments are sufficiently comparable.
- The original and current duty cycles are sufficiently comparable.
- The original and current interfaces and installation conditions are sufficiently comparable.
- The original and current safety roles and failure consequences are sufficiently comparable.
- Any non-comparable differences are addressed by additional evidence or explicit limitations.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.3.3.2(c); 5.3.2.2(b)-(c)

</div>

</section>

<section class="rule alternate" data-rule="SU.6" markdown="1">

<a id="su6"></a>

### SU.6: Do not dismiss operational feedback because it is non-reproducible or non-injury

<div class="statement" markdown="1">

**Guideline**

When a claim relies on operational experience, field monitoring, incident history, or proven-in-use style reasoning, do not dismiss incidents, near misses, anomalies, or failure reports merely because they have not recurred, cannot yet be reproduced, or did not lead to harm.

</div>

**Why**

Operational feedback is often used to support claims about residual risk, rarity, adequacy of existing controls, or continued acceptability in service. In those branches, non-injury or non-reproducibility does not make a signal irrelevant. Several weak signals together may show that the argument is less reliable than it appears.

**Review prompts**
- Is this branch relying on operational experience or field feedback as part of its support?
- Are incidents defined broadly enough to include near misses, close calls, and anomalies that could have led to harm?
- Is adverse operational feedback being screened out too aggressively?
- Is the argument considering the combined signal from multiple incidents or anomalies?
- Is adverse operational evidence explicitly recorded, evaluated, and addressed?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [LF.7](#lf7): Cite SU.6 when field feedback is dismissed because it caused no harm or could not be reproduced. Cite LF.7 for other unfavourable results left unanswered.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Residual risk from unexpected roadside object encounters is acceptable in operation.
Support: field incident history and operational monitoring.
Note: Three roadside-object anomalies were reported, but none caused injury and none could be reproduced, so they are not safety-relevant.

</div>

<div class="problem" markdown="1">

*Problem*

The argument uses operational feedback but dismisses adverse signals simply because they were non-injury and non-reproducible; together they may indicate the rarity assumption is less reliable than it appears.

</div>

<div class="good" markdown="1">

*Good*

Claim: Residual risk from unexpected roadside object encounters is acceptable in operation.
Support: field incident history and operational monitoring.
Treatment: The three anomalies are recorded, grouped, and evaluated as negative field feedback. The argument explains whether they challenge the rarity assumption, whether they show a gap in object coverage, and whether more analysis or mitigation is needed.

</div>

<div class="references" markdown="1">

**References**

RA 1205, ONR SAPs, UL 4600 5.3.3.2(d)

</div>

</section>

<section class="rule" data-rule="SU.7" markdown="1">

<a id="su7"></a>

### SU.7: Do not argue low risk from operational experience or unvalidated simulation alone

<div class="statement" markdown="1">

**Guideline**

Do not infer low risk for a known hazard solely from uneventful operational history or from simulation whose credibility for the claim has not been demonstrated.

</div>

**Why**

Operational exposure can miss catastrophic but rare outcomes. Simulation can miss modeling defects and abstraction errors.

**Review prompts**
- Is simulation alone being treated as enough to show low risk?
- Is operational history alone being treated as enough to show low risk?
- Has simulation validity for this claim not been shown?
- Are corroborating evidence, scenario limits, or model limitations missing?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Collision risk with cut-in vehicles is low.
Evidence: Simulation results SIM-12.
Justification: No collisions were observed in the simulation results, therefore the risk is low.

</div>

<div class="problem" markdown="1">

*Problem*

The branch treats simulation results alone as sufficient proof that risk is low, without showing that the simulation is valid for this claim, that the modeled scenarios are adequate, or that important model limitations are understood.

</div>

<div class="good" markdown="1">

*Good*

Claim: Collision risk with cut-in vehicles is acceptably low.
Evidence:
- Simulation results SIM-12.
- Track test report TR-08.
- Field incident review FR-03.
Argument: Why SIM-12 is valid for this hazard and what scenario space it covers; what limitations remain in the simulation model; how TR-08 corroborates important behaviors in representative test conditions; how FR-03 is used to check whether operational experience challenges the claim.

</div>

<div class="references" markdown="1">

**References**

UNECE ADS safety case clauses, ISO 21448:2022, UL 4600 5.3.3.2(i)-(j); 5.4.2.1(c)

</div>

</section>

<section class="rule alternate" data-rule="SU.8" markdown="1">

<a id="su8"></a>

### SU.8: Do not assume human data or human-designed tests cover autonomy-specific failures

<div class="statement" markdown="1">

**Guideline**

Do not assume that human-operated data sets or human-designed test plans are sufficient to cover autonomy-specific failures or edge cases.

</div>

**Why**

Autonomous systems can encounter operating situations and failure combinations that are uncommon in human driving. Human-derived data and human-designed tests may therefore miss important autonomy-specific risks.

**Review prompts**
- Is the claim supported mainly by human-operated data or human-designed tests?
- Could the autonomous system encounter situations or create hazards that are uncommon in human driving?
- Are autonomy-specific failure modes and edge cases explicitly considered?
- Is there evidence that the test basis covers autonomy-specific failures, not only human-driving situations?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Planning failure modes are adequately covered by the test set.
Evidence: Scenario Selection Report SSR-04.
Justification: The scenario set is based on human-driven fleet data and therefore covers relevant road situations.

</div>

<div class="problem" markdown="1">

*Problem*

The branch assumes that human-driven data is enough to cover planning failures, but the autonomous planner may enter unusual states or produce behaviors that human drivers would not normally create.

</div>

<div class="good" markdown="1">

*Good*

Claim: Planning failure modes are adequately covered by the test set.
Evidence:
- Scenario Selection Report SSR-04.
- Planner Failure Analysis Report PFA-03.
- Edge Case Test Specification ETS-07.
Justification: Coverage is based not only on human-driven scenarios, but also on autonomy-specific planner failure analysis and identified edge cases.

</div>

<div class="references" markdown="1">

**References**

ISO 21448:2022 7.1-7.4; 9.1-9.3; 10-11, UL 4600 5.3.3.2(e); 5.3.3.2(g); 5.4.2.2(b)

</div>

</section>

<section class="rule" data-rule="SU.10" markdown="1">

<a id="su10"></a>

### SU.10: Keep assumptions bounded, specific, and monitorable

<div class="statement" markdown="1">

**Guideline**

Do not use assumptions that are broader than the claim scope or so vague that they cannot be checked, challenged, or monitored.

</div>

**Why**

Over-broad assumptions can make a claim appear closed while removing most of its review value. If an argument depends on an assumption, the assumption should be narrow enough to understand, evaluate, and monitor where needed.

**Review prompts**
- Is the assumption matched to the scope of the claim it constrains?
- Can the assumption be checked, challenged, or monitored?
- Does the assumption hide several different dependencies that should be separated?
- Would the branch become clearer if the assumption were narrowed or split?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Traffic signal interpretation is sufficiently reliable for safe intersection handling.
Assumption: Infrastructure behaves correctly.

</div>

<div class="problem" markdown="1">

*Problem*

The assumption is too broad; it does not identify which infrastructure, which behaviors, which authorities, or what kinds of failure are being assumed away, so it cannot be checked, challenged, or monitored.

</div>

<div class="good" markdown="1">

*Good*

Claim: Traffic signal interpretation is sufficiently reliable for safe intersection handling.
Assumption: Within the defined ODD, traffic signals managed by the identified road authorities are assumed to conform to the referenced control standard.
Monitoring: Violations are tracked through field feedback and incident analysis.

Or, if several dependencies are involved, split into multiple assumptions:
- Traffic signal installations in the defined ODD conform to the referenced control standard.
- Detected traffic signal anomalies are captured through field feedback.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.4.2.2(a)(3); 10.5.1.2(b),(h); 12.5.1.2(c)(1); 12.5.2.2(b), GSN v3 1:2.2.12; 1:2.2.17

</div>

</section>

<section class="rule alternate" data-rule="SU.11" markdown="1">

<a id="su11"></a>

### SU.11: Make plausible reviewer challenges explicit and resolve them

<div class="statement" markdown="1">

**Guideline**

When review raises a plausible What if X? challenge, make that challenge explicit and resolve it visibly in the safety case. Depending on the method, this may be represented as a GSN Counter Claim, a CAE defeater, or another explicit challenge element. The resolution may reject the challenge, narrow or revise the original claim, add supporting evidence, introduce assumptions and monitoring, or leave a visible open issue if the matter is not yet resolved.

</div>

**Why**

A credible safety case should not leave plausible challenges only in review comments or reviewer intuition. Good reviews expose weaknesses early. Making the challenge explicit helps ensure that it is either resolved properly or left visible until it is resolved.

**Review prompts**
- What exactly is the reviewer challenge?
- Should this challenge be made explicit as a Counter Claim, defeater, or other challenge element?
- Has the challenge been rejected, sustained, or left unresolved?
- If sustained, has the original branch been updated appropriately?
- If unresolved, is the open issue visible and traceable?
- For evidence that challenges an element directly, is that challenge answered, accepted, or visibly open?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [SU.1](#su1): Cite SU.1 when a plausible doubt has not been raised in the argument at all. Cite SU.11 when a challenge has been raised, in review or as a challenge element, and is not carried to a visible resolution.
- [LF.7](#lf7): Cite SU.11 when a raised challenge remains unresolved. Cite LF.7 when the argument overlooks an unfavourable result in the evidence.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Initial branch:
Claim: Fallback behavior is acceptably safe.
Reviewer challenge raised informally: What if localization drops out during fallback?
The challenge is not promoted into the safety case and remains in review notes only.

</div>

<div class="problem" markdown="1">

*Problem*

A plausible reviewer challenge has been left in review comments and reviewer intuition rather than made explicit in the safety case, so it cannot be tracked, resolved, or shown as an open issue.

</div>

<div class="good" markdown="1">

*Good*

Make the challenge explicit:
Challenge: Fallback behavior may not be acceptably safe if localization drops out during fallback.
Representation: In GSN this may be shown as a Counter Claim; in CAE this may be shown as a defeater.
Status: Undeveloped (while analysis is ongoing).

Possible resolutions:
- Challenge rejected: Add evidence (Fallback localization analysis FLA-04, Fallback test report FTR-09); claim retained.
- Challenge sustained: Narrow the claim to "Fallback behavior is acceptably safe under conditions with validated localization continuity."
- Challenge partly sustained: Add dependency "Localization continuity is maintained during fallback" plus monitoring of continuity violations.
- Not yet resolved: Open Issue "Impact of localization dropout during fallback remains unresolved and requires additional analysis."

</div>

<div class="references" markdown="1">

**References**

CAE Review and Challenge, CAE Defeaters, RA 1205, UL 4600 5.3.2.2(a); 5.3.2.3(c)(1)-(2); 5.4.2.2(b); 5.4.2.3(a), GSN v3

</div>

</section>

## LF. Logical fallacy rules

These guideline entries identify reasoning errors that weaken safety arguments. They are intended to support the development and review of safety cases by helping authors and reviewers examine whether claims, strategies, and evidence are argued soundly.

<section class="rule" data-rule="LF.1" markdown="1">

<a id="lf1"></a>

### LF.1: Avoid circular reasoning

<div class="statement" markdown="1">

**Guideline**

Do not support a claim by restating it, renaming it, or assuming it in the support.

</div>

**Why**

Circular support creates the appearance of argument without adding any new support.

**Review prompts**
- Would the support still work if the parent claim were not assumed true?
- Is the same conclusion being repeated with different words?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.2](#ar2): Cite LF.1 when the sub-claims restate the claim. Cite AR.2 when they are different claims and the rule connecting them to the parent is missing or unclear.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

The system is acceptably safe because the safety case shows acceptable safety.

</div>

<div class="problem" markdown="1">

*Problem*

The support restates the claim using different words; it provides no independent grounds for the conclusion.

</div>

<div class="good" markdown="1">

*Good*

The system is acceptably safe because hazards H1-H12 are mitigated by controls C1-C8, and the controls are verified by reports VR-01 to VR-08 against acceptance criteria AC-01 to AC-12.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006, UL 4600 5.3.3.1(a); 5.3.3.2(a); 5.3.3

</div>

</section>

<section class="rule alternate" data-rule="LF.2" markdown="1">

<a id="lf2"></a>

### LF.2: Avoid irrelevant premises

<div class="statement" markdown="1">

**Guideline**

Do not use evidence or supporting statements that may be true but do not support the immediate claim being made.

</div>

**Why**

A common defect is to attach true or relevant material to the wrong claim, so the branch appears supported even though the actual inference is missing.

**Review prompts**
- Does this evidence support this exact claim?
- Is the evidence only relevant to a different or neighboring claim?
- Is the missing support actually a different intermediate claim that has not been stated?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [LF.5](#lf5): Cite LF.2 when the premise concerns a different property, event or inference from the one the immediate claim requires. Cite LF.5 when the evidence bears on that property or event but its sample or operating conditions do not justify the claimed breadth. Insufficient coverage alone is not irrelevance.
- [RD.3](#rd3): Cite RD.3 when a stated limitation of relevant support is hidden at the claim. Cite LF.2 when the premise concerns a different property or event. A stated exclusion alone does not establish irrelevance. If the limitation is visible but the claim still overgeneralizes, assess LF.5.
- [AR.2](#ar2): Cite LF.2 when a sub-claim concerns something other than what the claim asserts. Cite AR.2 when the sub-claims bear on the claim and the rule connecting them to it is missing or unclear.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Brake fault handling is acceptable.
Evidence: Brake fault handling requirements are documented.

</div>

<div class="problem" markdown="1">

*Problem*

Documented requirements may be necessary, but they do not by themselves show that brake fault handling is acceptable; the inferential link between requirements existing and acceptable fault handling is missing.

</div>

<div class="good" markdown="1">

*Good*

Claim: Brake fault handling is acceptable.
Sub-claims:
- Brake fault handling requirements are correctly defined.
- Implemented brake fault handling satisfies the defined requirements.
Evidence:
- Brake fault handling requirements specification BRS-04.
- Brake fault handling verification report BVR-09.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006, UL 4600 5.3.3.1(a); 5.3.3.2(a); 5.3.2.1(a)(1)

</div>

</section>

<section class="rule" data-rule="LF.3" markdown="1">

<a id="lf3"></a>

### LF.3: Avoid arguing from ignorance

<div class="statement" markdown="1">

**Guideline**

Do not treat lack of discovered evidence against a claim as positive evidence for the claim.

</div>

**Why**

Not finding a problem is not the same as showing that the problem does not exist. Claims about completeness or absence need support from the search basis, scope, and adequacy of the methods used.

**Review prompts**
- Is not found being treated as does not exist?
- Is the claim really about completeness of the search, rather than absolute absence?
- Was the search for contrary evidence demonstrably adequate for the stated scope?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: No other credible hazards exist.
Evidence: HARA report HAR-03.
Justification: The HARA identified all relevant hazards, and no further hazards were found.

</div>

<div class="problem" markdown="1">

*Problem*

The branch treats absence of newly discovered hazards as proof that no other credible hazards exist, rather than as a bounded completeness claim about the search.

</div>

<div class="good" markdown="1">

*Good*

Claim: Hazard identification is sufficiently complete for the defined scope.
Context: Applies to the defined item, ODD, and lifecycle scope.
Evidence:
- HARA report HAR-03.
- STPA report STP-02.
- Hazard review record HRR-07.
Justification: Complementary hazard identification methods and review coverage have been applied for the defined scope.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006, UL 4600 5.3.3.1(a); 5.3.3.2(a); 5.4.2.3(a)

</div>

</section>

<section class="rule alternate" data-rule="LF.4" markdown="1">

<a id="lf4"></a>

### LF.4: Avoid unjustified comparison or unjustified distinction

<div class="statement" markdown="1">

**Guideline**

Do not claim that one case is equivalent to, safer than, better than, or different from another unless the basis of comparison or distinction is explicit and relevant to the claim being made.

</div>

**Why**

Comparison-based arguments can look persuasive while hiding differences in scope, operating conditions, metrics, evidence quality, or confidence. Distinctions can also be misused to dismiss relevant comparators without showing why the difference matters.

**Review prompts**
- What exactly is being compared or distinguished?
- Is the basis of comparison or distinction explicit?
- Are the compared cases matched in scope, operating conditions, metrics, and confidence level?
- If a difference is claimed, is it shown why that difference matters to the argument?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: The autonomous vehicle is safer than a human driver.
Evidence: Simulation report SIM-09.
Justification: The autonomous vehicle had fewer simulated collisions than the human-driver baseline.

</div>

<div class="problem" markdown="1">

*Problem*

The comparison may be unjustified if the simulation conditions, scenario coverage, driver model, metrics, and confidence are not shown to be appropriate and comparable.

</div>

<div class="good" markdown="1">

*Good*

Claim: For the defined ODD and stated comparison metric, the autonomous vehicle has lower collision rate than the specified human-driver baseline.
Context: Comparison applies to ODD-A, metric M1, and baseline definition BD-02.
Evidence:
- Simulation report SIM-09.
- Baseline comparison report BCR-03.
- Scenario validity report SVR-04.
Justification: The compared cases use matched scope, scenarios, metrics, and confidence basis.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006, UL 4600 5.3.3.1(a); 5.3.3.2(a); 5.3.3.2(c)

</div>

</section>

<section class="rule" data-rule="LF.5" markdown="1">

<a id="lf5"></a>

### LF.5: Avoid sample-size and representativeness fallacies

<div class="statement" markdown="1">

**Guideline**

Do not generalize too far from too little data, or from data that does not match the operating context being claimed.

</div>

**Why**

A small or skewed data set can support only a correspondingly narrow claim.

**Review prompts**
- Is the sample size adequate for the confidence implied?
- Does the data distribution match the ODD and edge cases?
- Is the claim broader than the sample supports?
- Does the evidence cover the conditions the claim names, or is a kind of evidence a critical reviewer would expect for those conditions absent?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [SU.4](#su4): Cite SU.4 when only operational experience can close the gap, so the claim needs monitoring and re-assessment triggers. Cite LF.5 when more or better design-time evidence could close it.
- [LF.7](#lf7): Cite LF.7 when the case contains unfavourable results or anomalies that the argument leaves unanswered. Cite LF.5 when the evidence is favourable but too narrow, or of the wrong kind, for the breadth of the claim.
- [EV.5](#ev5): Cite EV.5 when the argument does not state what makes its evidence sufficient. Cite LF.5 when it does, or the evidence shows it, and the sample is too small or unrepresentative for the claim.
- [RD.3](#rd3): Cite RD.3 only when the case or cited evidence says what is excluded, not covered or unresolved and the claim and its local context hide it. A reported range, sample or date describes test conditions. Cite LF.5 when comparing those conditions with the claim reveals overgeneralization.
- [SU.1](#su1): Cite LF.5 when the claim generalizes beyond the reported test conditions. Cite SU.1 only for a distinct overlooked challenge.
- [LF.2](#lf2): Cite LF.2 when the premise concerns a different property, event or inference from the one the immediate claim requires. Cite LF.5 when the evidence bears on that property or event but its sample or operating conditions do not justify the claimed breadth. Insufficient coverage alone is not irrelevance.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: The item is acceptably safe across the defined ODD.
Evidence: Road test report RTR-05 covering 12 daylight highway runs in dry conditions.
Justification: No safety-critical events were observed during testing.

</div>

<div class="problem" markdown="1">

*Problem*

The claim covers the full ODD, but the evidence covers only a small and narrow subset of operating conditions; the sample is too limited in size and representativeness to support the broader claim.

</div>

<div class="good" markdown="1">

*Good*

Either narrow the claim:
Claim: The item is acceptably safe for the tested daytime highway subset of the ODD.
Context: Applies only to dry daytime highway operation under the conditions covered in RTR-05.
Evidence: Road test report RTR-05.

Or expand the evidence to match the broader claim:
Claim: The item is acceptably safe across the defined ODD.
Evidence:
- Road test report RTR-05.
- Night and weather test report NWT-03.
- Scenario coverage analysis SCA-04.
- Edge-case test report ETR-02.
Justification: The combined evidence set provides coverage across the claimed ODD, including relevant distributions and edge cases.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006

</div>

</section>

<section class="rule alternate" data-rule="LF.6" markdown="1">

<a id="lf6"></a>

### LF.6: Avoid pseudo-precision

<div class="statement" markdown="1">

**Guideline**

Do not present numerical precision beyond what the evidence, model, assumptions, or method can justify.

</div>

**Why**

A highly precise number can give a false impression of certainty. When uncertainty, confidence, model limits, or input assumptions are weak, the stated precision should reflect that.

**Review prompts**
- Does the number imply a level of certainty the method cannot support?
- Are uncertainty, assumptions, and confidence bounds stated where needed?
- Is the stated precision greater than the quality of the underlying evidence or model?
- Would a rounded value or bounded statement better reflect the real knowledge state?

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Residual collision risk is 3.742 x 10^-7 per hour.
Evidence: Quantitative risk analysis report QRA-05.

</div>

<div class="problem" markdown="1">

*Problem*

The stated value suggests a level of certainty that may not be justified by the model assumptions, input data quality, scenario coverage, or confidence bounds.

</div>

<div class="good" markdown="1">

*Good*

Claim: Residual collision risk is below the accepted threshold for the defined operating conditions.
Context: Applies under the assumptions and scenario scope defined in QRA-05.
Evidence: Quantitative risk analysis report QRA-05.
Justification: The result is reported with precision consistent with model uncertainty and stated confidence.

Or, where a numeric claim is still appropriate:
Claim: Residual collision risk is estimated to be on the order of 10^-7 per hour for the defined operating conditions.
Context: Estimate is subject to the assumptions, uncertainty, and confidence limits stated in QRA-05.
Evidence: Quantitative risk analysis report QRA-05.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006

</div>

</section>

<section class="rule" data-rule="LF.7" markdown="1">

<a id="lf7"></a>

### LF.7: Avoid cherry-picking and ignoring counter-evidence

<div class="statement" markdown="1">

**Guideline**

Do not present only the favourable part of the evidence. Where the cited evidence, its stated limitations, or other material in the case contains unfavourable results, failures, or anomalies relevant to the claim, answer them in the argument, by explaining why they do not undermine the claim, narrowing the claim, or adding support.

</div>

**Why**

A safety case becomes misleading when it presents only the supporting part of its evidence and leaves unanswered the results that could weaken, limit, or challenge the claim. The recognisable shape is a result or statement in the case that runs against the claim, with nothing in the argument responding to it, or evidence cited as a selected subset of a larger result set. Evidence that is favourable but too narrow for the claim is LF.5.

**Review prompts**
- Does the case contain unfavourable results, failures, or anomalies that run against this claim?
- Is the evidence cited selectively, for example only the passing runs or a chosen subset?
- Is each unfavourable result answered, by explanation, a narrower claim, or added support?
- Would the claim still read the same way if the unfavourable results were placed next to it?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [LF.5](#lf5): Cite LF.5 when the evidence is favourable but too narrow, or of the wrong kind, for the breadth of the claim. Cite LF.7 when the case contains unfavourable results that the argument leaves unanswered.
- [SU.6](#su6): Cite SU.6 when the unanswered material is operational feedback dismissed because it caused no harm or could not be reproduced. Cite LF.7 for other unfavourable results.
- [SU.11](#su11): Cite SU.11 when the unanswered material is a raised challenge, such as a counter claim or defeater. Cite LF.7 when it is an unfavourable result in the evidence.
- [RD.3](#rd3): Cite RD.3 for a hidden limitation when the text says what is excluded, not covered or unresolved. A stated exclusion is not an unfavourable result. Cite LF.7 when the evidence records an adverse result that the argument leaves unanswered.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Emergency braking stopping distance meets acceptance criterion AC-BRK-04.
Evidence: Braking test report BTR-06, section 4, passing runs.
The same report, section 5, records three low-friction runs in which stopping distance exceeded AC-BRK-04.

</div>

<div class="problem" markdown="1">

*Problem*

The argument cites the favourable runs and leaves unanswered the failing runs recorded in the same report; a reviewer is left to discover that the evidence partly contradicts the claim.

</div>

<div class="good" markdown="1">

*Good*

Claim: Emergency braking stopping distance meets acceptance criterion AC-BRK-04 on dry and wet surfaces.
Evidence: Braking test report BTR-06, sections 4 and 5, all runs.
Context: Claim excludes low-friction surfaces, where three runs in BTR-06 section 5 exceeded AC-BRK-04.
Open issue: Low-friction braking is argued in the separate branch for friction-limited operation.

Or, if the failing runs are explained rather than excluded:
Justification: The three low-friction runs in BTR-06 section 5 used a tyre set outside the vehicle specification; repeat runs with specified tyres, BTR-07 section 2, meet AC-BRK-04.

</div>

<div class="references" markdown="1">

**References**

Greenwell et al. 2006

</div>

</section>

## RD. Rhetorical device rules

These guideline entries identify presentation choices that affect how safety arguments are understood and reviewed. They help distinguish between wording that improves clarity and wording that increases confidence without increasing support.

<section class="rule" data-rule="RD.1" markdown="1">

<a id="rd1"></a>

### RD.1: Use explicit signposting of argument element roles

<div class="statement" markdown="1">

**Guideline**

Make it clear whether a statement is functioning as a claim, evidence reference, context, assumption, or justification.

</div>

**Why**

Review becomes harder when the reader must infer the role of a statement. Clear signposting reduces confusion between argument elements and makes the structure easier to inspect.

**Review prompts**
- Is the reader forced to infer the role of the statement?
- Are claims, context, assumptions, and justifications mixed together?
- Is evidence clearly identifiable as evidence rather than explanation or claim text?

**Example**

<div class="bad" markdown="1">

*Bad*

The braking controller is safe in automated mode with valid localization because tests passed.

</div>

<div class="problem" markdown="1">

*Problem*

The sentence mixes claim, context, assumption, and evidential reasoning in one statement; the reader must infer the role of each part.

</div>

<div class="good" markdown="1">

*Good*

Claim: Braking controller safety is acceptable.
Scope: Applies in automated mode.
Dependency: Valid localization is available.
Evidence: Brake controller verification report BVR-09.
Reasoning: The cited verification evidence is relevant to the defined operating conditions.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.3.3.1(b); 5.3.3.2(b), GSN v3 1:2.2.10-1:2.2.19; 1:2.3.2-1:2.3.6

</div>

</section>

<section class="rule alternate" data-rule="RD.2" markdown="1">

<a id="rd2"></a>

### RD.2: Use qualified confidence language

<div class="statement" markdown="1">

**Guideline**

Use confidence language that reflects the actual support and any open issues, not absolute assurance.

</div>

**Why**

Safety cases should communicate justified confidence, not absolute assurance when support is partial, bounded, or still open in some respects. This guideline is about how confident the wording is; a claim whose scope is stated nowhere in the branch, neither in the claim nor in its context, is AR.6, and scope written into the claim text is AR.7.

**Review prompts**
- Does the wording claim more certainty than the support gives?
- Does the wording overstate closure while issues remain open?
- Does the confidence language match the actual support?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.6](#ar6): Cite AR.6 when the branch states the claim's scope nowhere, neither in the claim nor in its context. Cite RD.2 when the wording claims more certainty than the support gives, wherever the scope is stated.
- [CL.5](#cl5): Cite CL.5 when an evaluative or universal term, such as safe or all, is left without a bound. Cite RD.2 when the wording asserts more certainty than the support gives, such as completely, proven, guaranteed or no risk. One claim can have both.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

The item is proven to be completely safe.

</div>

<div class="problem" markdown="1">

*Problem*

"Proven" and "completely" claim a certainty the support cannot give: the wording overstates closure and hides any unresolved uncertainty.

</div>

<div class="good" markdown="1">

*Good*

Claim: The item is acceptably safe.
Context: Daytime urban operation in ODD-A; acceptably safe means residual risk meets acceptance criterion AC-01.
Assumptions: A1-A4.
Open issue: OI-03, night rain behaviour, is not yet closed.

</div>

<div class="references" markdown="1">

**References**

UL 4600 5.3.3.1(b); 5.3.3.2(b); 5.2.3.3(d)

</div>

</section>

<section class="rule" data-rule="RD.3" markdown="1">

<a id="rd3"></a>

### RD.3: Keep known limitations visible where the claim is read

<div class="statement" markdown="1">

**Guideline**

Make known limitations of a claim's support, such as excluded conditions, partial coverage, and open issues, visible at the claim they qualify, through its wording, its context, or an explicit open issue. Do not leave them only in appendices, footnotes, or text that is not connected to the claim.

</div>

**Why**

A claim can appear stronger or broader than the argument supports when its known limits are easy to miss. A safety case is easier to review and trust when it shows not only supporting material but the limits that affect confidence in the claim, at the point where the claim is read. This guideline is about limitations the argument already knows; a doubt the argument has not considered is SU.1, and a condition the claim depends on is an assumption under SU.2.

**Review prompts**
- Are known limitations, exclusions, or open issues visible at the claim they qualify?
- Is a limitation stated only in an appendix, a footnote, or text that is not attached to the claim?
- Would a reviewer reading only the main branch be misled about the claim's scope?
- Is unresolved doubt made visible through a narrower claim, context, monitoring, or an open issue?

<div class="neighbours" markdown="1">

**Not to be confused with**
- [AR.6](#ar6): Cite AR.6 when what is missing is the subject, meaning, or scope of the claim itself. Cite RD.3 when it is a known limit of the support or its coverage.
- [SU.1](#su1): Cite RD.3 when the text says what is excluded, not covered or unresolved and the claim hides it. Cite SU.1 for a distinct overlooked challenge. A narrower test range alone gives no SU.1 finding.
- [EV.10](#ev10): Cite RD.3 when a known limitation is hidden from the reader of the claim. Cite EV.10 for unnecessary work product detail. Keep numbers that express a limitation visible.
- [LF.5](#lf5): Cite RD.3 only when the case or cited evidence says what is excluded, not covered or unresolved and the claim and its local context hide it. A reported range, sample or date describes test conditions. Cite LF.5 when comparing those conditions with the claim reveals overgeneralization.
- [LF.7](#lf7): Cite RD.3 for a hidden limitation when the text says what is excluded, not covered or unresolved. A stated exclusion is not an unfavourable result. Cite LF.7 when the evidence records an adverse result that the argument leaves unanswered.
- [LF.2](#lf2): Cite RD.3 when a stated limitation of relevant support is hidden at the claim. Cite LF.2 when the premise concerns a different property or event. A stated exclusion alone does not establish irrelevance. If the limitation is visible but the claim still overgeneralizes, assess LF.5.

</div>

**Example**

<div class="bad" markdown="1">

*Bad*

Claim: Perception robustness is acceptable.
Evidence: Perception validation report PVR-08.
A later appendix states that the reported results exclude heavy rain, dense fog, and severe occlusion.

</div>

<div class="problem" markdown="1">

*Problem*

The main claim appears broad, but important limiting conditions are only visible outside the main branch; a reviewer reading only the claim would be misled about its scope.

</div>

<div class="good" markdown="1">

*Good*

Claim: Perception robustness is acceptable for the validated visibility conditions.
Context: Claim excludes heavy rain, dense fog, and severe occlusion beyond the tested range defined in PVR-08.
Evidence: Perception validation report PVR-08.
Open issue: Robustness under severe occlusion remains unresolved and requires additional evidence.

</div>

<div class="references" markdown="1">

**References**

CAE Review and Challenge, CAE Defeaters, RA 1205, ONR, EASA guidance, UNECE ADS safety case clauses

</div>

</section>

<section class="rule alternate" data-rule="RD.4" markdown="1">

<a id="rd4"></a>

### RD.4: Avoid promotional and inflated language

<div class="statement" markdown="1">

**Guideline**

Do not use promotional, boastful, or image-enhancing language in the safety case.

</div>

**Why**

Safety arguments should build confidence through explicit claims, reasoning, and evidence, not through language intended to impress the reader.

**Review prompts**
- Does the wording sound promotional rather than argumentative?
- Would the sentence lose nothing important if the praise-like wording were removed?
- Is the wording trying to create confidence through tone rather than support?

**Example**

<div class="bad" markdown="1">

*Bad*

A world-class, cutting-edge safety architecture delivers outstanding assurance.

</div>

<div class="problem" markdown="1">

*Problem*

The wording uses promotional adjectives intended to impress the reader rather than to make a reviewable claim; removing the promotional language would lose nothing argumentative.

</div>

<div class="good" markdown="1">

*Good*

The architecture prevents hazardous actuation for fault classes F1-F4 under assumptions A1-A3.

</div>

<div class="references" markdown="1">

**References**

CAE guidance, OMG SACM 2.3, EASA guidance, RA 1205

</div>

</section>

<section class="rule" data-rule="RD.5" markdown="1">

<a id="rd5"></a>

### RD.5: Avoid passive voice when it hides agency

<div class="statement" markdown="1">

**Guideline**

Do not use passive wording when the identity of the actor matters to understanding, reviewing, or challenging the argument.

</div>

**Why**

When a review, judgment, approval, or decision is stated without naming who performed it, accountability becomes harder to inspect and challenge.

**Review prompts**
- Who performed the review, judgment, or approval?
- Does the wording hide who is responsible?
- Would naming the actor improve traceability or auditability?

**Example**

<div class="bad" markdown="1">

*Bad*

It was determined that the claim is adequately supported.

</div>

<div class="problem" markdown="1">

*Problem*

The passive wording hides who performed the determination; the reviewer cannot identify the responsible actor or hold the judgment to account.

</div>

<div class="good" markdown="1">

*Good*

Safety review board SRB-02 reviewed evidence E12-E19 and concluded that the claim is adequately supported.

</div>

<div class="references" markdown="1">

**References**

RA 1205, HSE review guidance

</div>

</section>

## Retired guidelines

These ids are no longer in use and will not be reused. Each entry names the guidelines that now carry its content, so a finding or a link that cites a retired id can still be followed.

<a id="ar3"></a>

### AR.3: Use context and assumptions deliberately

Retired in 0.8.0. It asked for the same thing as AR.7, moving scope and dependency clauses out of claim text, and its remaining half, whether the context a claim needs is present at all, is AR.6. Cite AR.7 for placement and AR.6 for missing context. Now covered by [AR.7](#ar7), [AR.6](#ar6).

<a id="su9"></a>

### SU.9: Document unstated assumptions at the point of use

Retired in 0.8.0. Merged into SU.2, which now also requires an assumption to be stated where it constrains the argument and applies to claims and context as well as assumption elements. Now covered by [SU.2](#su2).

<a id="rd6"></a>

### RD.6: Do not bury important limitations or hidden assumptions

Retired in 0.8.0. It was the negative form of RD.3. Buried limitations are now RD.3, which keeps known limitations visible where the claim is read; hidden assumptions are SU.2. Now covered by [RD.3](#rd3), [SU.2](#su2).
<!-- END GENERATED: guidelines -->
