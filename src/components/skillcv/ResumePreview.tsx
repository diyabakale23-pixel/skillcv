import type { CSSProperties, ReactElement } from "react";
import {
  bulletLines,
  additionalGroups,
  dateRange,
  hasText,
  isBlank,
  sectionsPresent,
  skillGroups,
  type ResumeContent,
} from "@/lib/resume";
import { templateById, type TemplateDef, type TemplateId } from "@/lib/templates";

/** Guidance shown ONLY when nothing has been entered. It is labelled and never exported. */
const guide = (t: string) => <span className="italic text-neutral-400">{t}</span>;

/** A4-proportioned, light "paper" preview of the resume in the chosen template. Uses only the user's content. */
export function ResumePreview({
  content,
  template,
  className,
  def,
}: {
  content: ResumeContent;
  template: TemplateId;
  className?: string;
  /** Preview an unsaved layout (the custom template editor) instead of looking `template` up. */
  def?: TemplateDef;
}) {
  const t = def ?? templateById(template);
  const blank = isBlank(content);
  const present = sectionsPresent(content);
  const { personal: p, professional: pr } = content;
  const font = t.serif
    ? "Georgia, 'Times New Roman', serif"
    : "Inter, 'Helvetica Neue', Arial, sans-serif";
  const accent = t.accent;
  const headStyle: CSSProperties = {
    fontFamily: font,
    color: accent,
    borderBottom: t.heading === "rule" ? "1px solid #9ca3af" : undefined,
    textTransform: t.heading === "plain" ? "none" : "uppercase",
    letterSpacing: t.heading === "caps" ? "0.08em" : undefined,
  };
  const Head = ({ children }: { children: string }) => (
    <h3 className="mb-1 mt-3 pb-0.5 text-[11px] font-bold" style={headStyle}>
      {children}
    </h3>
  );
  const contact = [p.email, p.phone, p.location].filter(hasText);
  const links = [
    ["LinkedIn", p.linkedin],
    ["GitHub", p.github],
    ["Portfolio", p.portfolio],
  ].filter(([, u]) => hasText(u!));
  const Bullets = ({ text }: { text: string }) => (
    <ul className="ml-4 list-disc">
      {bulletLines(text).map((b, i) => (
        <li key={i}>{b}</li>
      ))}
    </ul>
  );

  const sections: Record<string, ReactElement | null> = {
    summary:
      present.summary || blank ? (
        <section key="summary">
          {(hasText(pr.summary) || blank) && (
            <>
              <Head>Summary</Head>
              <p>
                {blank
                  ? guide(
                      "Write 2–4 sentences about who you are, your strongest skills and the role you want.",
                    )
                  : pr.summary}
              </p>
            </>
          )}
          {hasText(pr.objective) && (
            <>
              <Head>Career Objective</Head>
              <p>{pr.objective}</p>
            </>
          )}
        </section>
      ) : null,
    experience:
      present.experience || blank ? (
        <section key="experience">
          <Head>Experience</Head>
          {blank ? (
            <p>
              {guide(
                "Job title, company and dates, then bullet points describing what you did and achieved. No experience? Skip this section.",
              )}
            </p>
          ) : (
            content.experience
              .filter((x) => hasText(x.company) || hasText(x.title))
              .map((x, i) => (
                <div key={i} className="mb-1.5">
                  <div>
                    <b>{x.title}</b>
                    {x.company && `, ${x.company}`}
                    {x.employment_type && ` (${x.employment_type})`}
                  </div>
                  {dateRange(x.start_date, x.end_date, x.current) && (
                    <div className="italic text-neutral-500">
                      {dateRange(x.start_date, x.end_date, x.current)}
                    </div>
                  )}
                  <Bullets text={x.responsibilities} />
                  {hasText(x.achievements) && (
                    <>
                      <div className="italic text-neutral-500">Key achievements</div>
                      <Bullets text={x.achievements} />
                    </>
                  )}
                </div>
              ))
          )}
        </section>
      ) : null,
    education:
      present.education || blank ? (
        <section key="education">
          <Head>Education</Head>
          {blank ? (
            <p>
              {guide("Degree, specialization, college/university, years and CGPA or percentage.")}
            </p>
          ) : (
            content.education
              .filter((e) => hasText(e.degree) || hasText(e.institution))
              .map((e, i) => {
                const deg = [e.degree, e.specialization].filter(hasText).join(", ");
                const meta = [
                  dateRange(e.start_year, e.end_year),
                  hasText(e.grade) ? `CGPA/Percentage: ${e.grade}` : "",
                ]
                  .filter(Boolean)
                  .join("  |  ");
                return (
                  <div key={i} className="mb-1">
                    <div>
                      {deg && <b>{deg}</b>}
                      {e.institution && `${deg ? " — " : ""}${e.institution}`}
                    </div>
                    {meta && <div className="text-neutral-500">{meta}</div>}
                  </div>
                );
              })
          )}
        </section>
      ) : null,
    skills:
      present.skills || blank ? (
        <section key="skills">
          <Head>Skills</Head>
          {blank ? (
            <p>
              {guide(
                "Group your skills: languages, frameworks, databases, tools. Only list skills you really have.",
              )}
            </p>
          ) : (
            skillGroups(content).map(([n, v]) => (
              <div key={n}>
                <b>{n}:</b> {v.join(", ")}
              </div>
            ))
          )}
        </section>
      ) : null,
    projects:
      present.projects || blank ? (
        <section key="projects">
          <Head>Projects</Head>
          {blank ? (
            <p>
              {guide(
                "Project title, what it does, technologies used and a link. Great for showing practical skills.",
              )}
            </p>
          ) : (
            content.projects
              .filter((x) => hasText(x.title))
              .map((x, i) => (
                <div key={i} className="mb-1.5">
                  <div>
                    <b>{x.title}</b>
                    {[
                      ["Project", x.url],
                      ["GitHub", x.github],
                    ]
                      .filter(([, u]) => hasText(u!))
                      .map(([l, u]) => (
                        <span key={l}>
                          {" "}
                          —{" "}
                          <a href={u} target="_blank" rel="noreferrer" style={{ color: accent }}>
                            {l}
                          </a>
                        </span>
                      ))}
                  </div>
                  <Bullets text={x.description} />
                  {x.technologies.length > 0 && (
                    <div className="italic text-neutral-500">
                      Technologies: {x.technologies.join(", ")}
                    </div>
                  )}
                </div>
              ))
          )}
        </section>
      ) : null,
    certifications: present.certifications ? (
      <section key="certifications">
        <Head>Certifications</Head>
        {content.certifications
          .filter((x) => hasText(x.name))
          .map((x, i) => (
            <div key={i}>
              <b>{x.name}</b>
              {x.issuer && ` — ${x.issuer}`}
              {x.issue_date && ` (${x.issue_date})`}
            </div>
          ))}
      </section>
    ) : null,
    additional: present.additional ? (
      <section key="additional">
        <Head>Additional Information</Head>
        {additionalGroups(content).map(([n, v]) => (
          <div key={n} className="mb-1">
            <b>{n}</b>
            <ul className="ml-4 list-disc">
              {v.map((x, i) => (
                <li key={i}>{x}</li>
              ))}
            </ul>
          </div>
        ))}
      </section>
    ) : null,
  };

  return (
    <div className={className} aria-label="Resume preview">
      {blank && (
        <div className="mb-2 rounded-md bg-navy/60 px-3 py-1.5 text-center text-xs text-teal-light">
          Preview — nothing entered yet. The grey italic text is guidance and won't appear in your
          resume.
        </div>
      )}
      <div
        className="resume-paper mx-auto aspect-[210/297] w-full overflow-hidden bg-white p-[6%] text-[10px] leading-[1.45] text-neutral-800 shadow-card"
        style={{ fontFamily: font }}
      >
        <header style={{ textAlign: t.align }}>
          <h2
            style={{
              fontFamily: font,
              fontSize: t.nameSize * 0.62,
              color: t.id === "classic" ? "#000" : accent,
              lineHeight: 1.1,
            }}
            className="font-bold"
          >
            {hasText(p.full_name) ? p.full_name : blank ? guide("Your Full Name") : ""}
          </h2>
          {(hasText(pr.job_title) || blank) && (
            <div className="text-[11px] text-neutral-600">
              {hasText(pr.job_title) ? pr.job_title : guide("Target job title")}
            </div>
          )}
          {(contact.length > 0 || links.length > 0 || blank) && (
            <div className="text-[9px] text-neutral-500">
              {blank
                ? guide("email · phone · location · LinkedIn · GitHub")
                : [...contact, ...links.map(([l, u]) => `${l}: ${u}`)].join("  |  ")}
            </div>
          )}
          {t.heading === "rule" && (
            <hr className="mt-1.5" style={{ borderColor: accent, borderTopWidth: 1.2 }} />
          )}
        </header>
        {t.order.map((k) => sections[k])}
      </div>
    </div>
  );
}
