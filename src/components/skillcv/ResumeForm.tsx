import type { ReactNode } from "react";
import { CheckCircle2, Plus, Trash2 } from "lucide-react";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { LinesInput, TagInput } from "./TagInput";
import { cn } from "@/lib/utils";
import {
  emptyCertification,
  emptyEducation,
  emptyExperience,
  emptyProject,
  hasText,
  sectionsPresent,
  type ResumeContent,
} from "@/lib/resume";

const EMPLOYMENT = ["", "Full-time", "Part-time", "Internship", "Contract", "Freelance", "Other"];
const SOFT_SUGGESTIONS = ["Communication", "Leadership", "Teamwork", "Problem-solving"];

function F({
  label,
  htmlFor,
  hint,
  className,
  children,
}: {
  label: string;
  htmlFor?: string;
  hint?: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className={cn("space-y-1.5", className)}>
      <Label htmlFor={htmlFor}>{label}</Label>
      {children}
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}
function Entry({
  title,
  onRemove,
  children,
}: {
  title: string;
  onRemove: () => void;
  children: ReactNode;
}) {
  return (
    <div className="space-y-3 rounded-xl border bg-card/50 p-4">
      <div className="flex items-center justify-between">
        <span className="text-sm font-semibold text-teal-light">{title}</span>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={onRemove}
          aria-label={`Remove ${title}`}
        >
          <Trash2 className="h-4 w-4" /> Remove
        </Button>
      </div>
      {children}
    </div>
  );
}
function Section({
  value,
  title,
  optional,
  done,
  children,
}: {
  value: string;
  title: string;
  optional?: boolean;
  done: boolean;
  children: ReactNode;
}) {
  return (
    <AccordionItem value={value} className="rounded-xl border bg-panel px-4">
      <AccordionTrigger className="py-4 hover:no-underline">
        <span className="flex items-center gap-2">
          <CheckCircle2
            className={cn("h-4 w-4", done ? "text-teal-bright" : "text-muted-foreground/40")}
            aria-label={done ? "Completed" : "Not completed"}
          />
          <span className="font-semibold">{title}</span>
          {optional && (
            <span className="rounded-full bg-navy px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
              Optional
            </span>
          )}
        </span>
      </AccordionTrigger>
      <AccordionContent className="space-y-4 pb-5">{children}</AccordionContent>
    </AccordionItem>
  );
}

/** All resume fields. Starts empty; nothing is pre-filled. Used by the builder and the upload review. */
export function ResumeForm({
  content: c,
  onChange,
  defaultOpen = ["personal", "professional"],
}: {
  content: ResumeContent;
  onChange: (c: ResumeContent) => void;
  defaultOpen?: string[];
}) {
  const edit = (fn: (d: ResumeContent) => void) => {
    const d = structuredClone(c);
    fn(d);
    onChange(d);
  };
  const present = sectionsPresent(c);
  const pi = (k: keyof ResumeContent["personal"]) => ({
    value: c.personal[k],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) =>
      edit((d) => {
        d.personal[k] = e.target.value;
      }),
  });
  const skillField = (k: keyof ResumeContent["skills"], label: string, ph: string) => (
    <F label={label} htmlFor={`sk-${k}`} hint="Type a skill and press Enter.">
      <TagInput
        id={`sk-${k}`}
        value={c.skills[k]}
        onChange={(v) =>
          edit((d) => {
            d.skills[k] = v;
          })
        }
        placeholder={ph}
      />
    </F>
  );

  return (
    <Accordion type="multiple" defaultValue={defaultOpen} className="space-y-3">
      <Section
        value="personal"
        title="Personal information"
        done={hasText(c.personal.full_name) && hasText(c.personal.email)}
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <F label="Full name" htmlFor="pi-name">
            <Input id="pi-name" maxLength={200} autoComplete="name" {...pi("full_name")} />
          </F>
          <F label="Email address" htmlFor="pi-email">
            <Input
              id="pi-email"
              type="email"
              maxLength={200}
              autoComplete="email"
              {...pi("email")}
            />
          </F>
          <F label="Phone number" htmlFor="pi-phone">
            <Input id="pi-phone" type="tel" maxLength={40} autoComplete="tel" {...pi("phone")} />
          </F>
          <F label="Location" htmlFor="pi-loc">
            <Input id="pi-loc" maxLength={200} placeholder="City, Country" {...pi("location")} />
          </F>
          <F label="LinkedIn URL" htmlFor="pi-li">
            <Input
              id="pi-li"
              inputMode="url"
              placeholder="https://linkedin.com/in/…"
              maxLength={2048}
              {...pi("linkedin")}
            />
          </F>
          <F label="GitHub URL" htmlFor="pi-gh">
            <Input
              id="pi-gh"
              inputMode="url"
              placeholder="https://github.com/…"
              maxLength={2048}
              {...pi("github")}
            />
          </F>
          <F label="Portfolio URL" htmlFor="pi-pf" className="sm:col-span-2">
            <Input
              id="pi-pf"
              inputMode="url"
              placeholder="https://…"
              maxLength={2048}
              {...pi("portfolio")}
            />
          </F>
        </div>
      </Section>

      <Section
        value="professional"
        title="Professional information"
        done={hasText(c.professional.job_title) && hasText(c.professional.summary)}
      >
        <F label="Desired job title" htmlFor="pr-title">
          <Input
            id="pr-title"
            maxLength={200}
            placeholder="The role you are applying for"
            value={c.professional.job_title}
            onChange={(e) =>
              edit((d) => {
                d.professional.job_title = e.target.value;
              })
            }
          />
        </F>
        <F
          label="Professional summary"
          htmlFor="pr-sum"
          hint="2-4 sentences. Only claim what is true."
        >
          <Textarea
            id="pr-sum"
            rows={4}
            maxLength={5000}
            value={c.professional.summary}
            onChange={(e) =>
              edit((d) => {
                d.professional.summary = e.target.value;
              })
            }
          />
        </F>
        <F label="Career objective (optional)" htmlFor="pr-obj">
          <Textarea
            id="pr-obj"
            rows={3}
            maxLength={5000}
            value={c.professional.objective}
            onChange={(e) =>
              edit((d) => {
                d.professional.objective = e.target.value;
              })
            }
          />
        </F>
      </Section>

      <Section value="education" title="Education" done={present.education}>
        {c.education.length === 0 && (
          <p className="text-sm text-muted-foreground">No education added yet.</p>
        )}
        {c.education.map((e, i) => (
          <Entry
            key={i}
            title={`Education ${i + 1}`}
            onRemove={() =>
              edit((d) => {
                d.education.splice(i, 1);
              })
            }
          >
            <div className="grid gap-3 sm:grid-cols-2">
              <F label="Degree" htmlFor={`ed-deg-${i}`}>
                <Input
                  id={`ed-deg-${i}`}
                  maxLength={200}
                  placeholder="e.g. B.E., B.Sc, MCA"
                  value={e.degree}
                  onChange={(ev) =>
                    edit((d) => {
                      d.education[i]!.degree = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Specialization" htmlFor={`ed-sp-${i}`}>
                <Input
                  id={`ed-sp-${i}`}
                  maxLength={200}
                  value={e.specialization}
                  onChange={(ev) =>
                    edit((d) => {
                      d.education[i]!.specialization = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="College / university" htmlFor={`ed-in-${i}`} className="sm:col-span-2">
                <Input
                  id={`ed-in-${i}`}
                  maxLength={200}
                  value={e.institution}
                  onChange={(ev) =>
                    edit((d) => {
                      d.education[i]!.institution = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Start year" htmlFor={`ed-s-${i}`}>
                <Input
                  id={`ed-s-${i}`}
                  inputMode="numeric"
                  maxLength={4}
                  placeholder="2021"
                  value={e.start_year}
                  onChange={(ev) =>
                    edit((d) => {
                      d.education[i]!.start_year = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Graduation year" htmlFor={`ed-e-${i}`}>
                <Input
                  id={`ed-e-${i}`}
                  inputMode="numeric"
                  maxLength={4}
                  placeholder="2025"
                  value={e.end_year}
                  onChange={(ev) =>
                    edit((d) => {
                      d.education[i]!.end_year = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="CGPA / percentage" htmlFor={`ed-g-${i}`}>
                <Input
                  id={`ed-g-${i}`}
                  maxLength={40}
                  placeholder="e.g. 8.4 or 85%"
                  value={e.grade}
                  onChange={(ev) =>
                    edit((d) => {
                      d.education[i]!.grade = ev.target.value;
                    })
                  }
                />
              </F>
            </div>
          </Entry>
        ))}
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() =>
            edit((d) => {
              d.education.push(emptyEducation());
            })
          }
        >
          <Plus /> Add education
        </Button>
      </Section>

      <Section value="experience" title="Work experience" optional done={present.experience}>
        <p className="text-sm text-muted-foreground">
          No work experience? Leave this empty and use Projects, Internships or Certifications
          instead.
        </p>
        {c.experience.map((x, i) => (
          <Entry
            key={i}
            title={`Experience ${i + 1}`}
            onRemove={() =>
              edit((d) => {
                d.experience.splice(i, 1);
              })
            }
          >
            <div className="grid gap-3 sm:grid-cols-2">
              <F label="Company name" htmlFor={`ex-co-${i}`}>
                <Input
                  id={`ex-co-${i}`}
                  maxLength={200}
                  value={x.company}
                  onChange={(ev) =>
                    edit((d) => {
                      d.experience[i]!.company = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Job title" htmlFor={`ex-ti-${i}`}>
                <Input
                  id={`ex-ti-${i}`}
                  maxLength={200}
                  value={x.title}
                  onChange={(ev) =>
                    edit((d) => {
                      d.experience[i]!.title = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Employment type" htmlFor={`ex-ty-${i}`}>
                <select
                  id={`ex-ty-${i}`}
                  className="h-10 w-full rounded-md border bg-input px-3 text-sm"
                  value={x.employment_type}
                  onChange={(ev) =>
                    edit((d) => {
                      d.experience[i]!.employment_type = ev.target.value;
                    })
                  }
                >
                  {EMPLOYMENT.map((o) => (
                    <option key={o} value={o}>
                      {o || "Select…"}
                    </option>
                  ))}
                </select>
              </F>
              <div className="grid grid-cols-2 gap-3">
                <F label="Start date" htmlFor={`ex-sd-${i}`}>
                  <Input
                    id={`ex-sd-${i}`}
                    maxLength={20}
                    placeholder="Jun 2024"
                    value={x.start_date}
                    onChange={(ev) =>
                      edit((d) => {
                        d.experience[i]!.start_date = ev.target.value;
                      })
                    }
                  />
                </F>
                <F label="End date" htmlFor={`ex-ed-${i}`}>
                  <Input
                    id={`ex-ed-${i}`}
                    maxLength={20}
                    placeholder="Aug 2024"
                    disabled={x.current}
                    value={x.current ? "" : x.end_date}
                    onChange={(ev) =>
                      edit((d) => {
                        d.experience[i]!.end_date = ev.target.value;
                      })
                    }
                  />
                </F>
              </div>
              <label className="flex items-center gap-2 text-sm sm:col-span-2">
                <input
                  type="checkbox"
                  className="h-4 w-4 accent-teal-bright"
                  checked={x.current}
                  onChange={(ev) =>
                    edit((d) => {
                      d.experience[i]!.current = ev.target.checked;
                    })
                  }
                />{" "}
                I currently work here
              </label>
            </div>
            <F label="Responsibilities" htmlFor={`ex-re-${i}`} hint="One point per line.">
              <Textarea
                id={`ex-re-${i}`}
                rows={4}
                maxLength={6000}
                value={x.responsibilities}
                onChange={(ev) =>
                  edit((d) => {
                    d.experience[i]!.responsibilities = ev.target.value;
                  })
                }
              />
            </F>
            <F
              label="Achievements"
              htmlFor={`ex-ac-${i}`}
              hint="One per line. Include numbers only if they are accurate."
            >
              <Textarea
                id={`ex-ac-${i}`}
                rows={3}
                maxLength={6000}
                value={x.achievements}
                onChange={(ev) =>
                  edit((d) => {
                    d.experience[i]!.achievements = ev.target.value;
                  })
                }
              />
            </F>
          </Entry>
        ))}
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() =>
            edit((d) => {
              d.experience.push(emptyExperience());
            })
          }
        >
          <Plus /> Add experience
        </Button>
      </Section>

      <Section
        value="skills"
        title="Technical skills"
        done={Object.values(c.skills).some((a) => a.length > 0)}
      >
        {skillField("languages", "Programming languages", "e.g. Python")}
        {skillField("frameworks", "Frameworks", "e.g. React")}
        {skillField("databases", "Databases", "e.g. MySQL")}
        {skillField("tools", "Developer tools", "e.g. Git")}
        {skillField("other", "Other technical skills", "e.g. REST APIs")}
      </Section>

      <Section value="soft" title="Soft skills" optional done={c.soft_skills.length > 0}>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Common soft skills">
          {SOFT_SUGGESTIONS.map((s) => {
            const on = c.soft_skills.some((x) => x.toLowerCase() === s.toLowerCase());
            return (
              <button
                key={s}
                type="button"
                aria-pressed={on}
                onClick={() =>
                  edit((d) => {
                    d.soft_skills = on
                      ? d.soft_skills.filter((x) => x.toLowerCase() !== s.toLowerCase())
                      : [...d.soft_skills, s];
                  })
                }
                className={cn(
                  "rounded-full border px-3 py-1 text-sm transition-colors",
                  on
                    ? "border-teal-bright bg-navy text-teal-light"
                    : "text-muted-foreground hover:border-teal-bright/50",
                )}
              >
                {s}
              </button>
            );
          })}
        </div>
        <p className="text-xs text-muted-foreground">
          Tap the ones that genuinely describe you, and add others below.
        </p>
        <TagInput
          value={c.soft_skills}
          onChange={(v) =>
            edit((d) => {
              d.soft_skills = v;
            })
          }
          placeholder="Other soft skill…"
        />
      </Section>

      <Section value="projects" title="Projects" optional done={present.projects}>
        {c.projects.map((p, i) => (
          <Entry
            key={i}
            title={`Project ${i + 1}`}
            onRemove={() =>
              edit((d) => {
                d.projects.splice(i, 1);
              })
            }
          >
            <F label="Project title" htmlFor={`pj-t-${i}`}>
              <Input
                id={`pj-t-${i}`}
                maxLength={200}
                value={p.title}
                onChange={(ev) =>
                  edit((d) => {
                    d.projects[i]!.title = ev.target.value;
                  })
                }
              />
            </F>
            <F
              label="Description"
              htmlFor={`pj-d-${i}`}
              hint="What it does and what you built. One point per line."
            >
              <Textarea
                id={`pj-d-${i}`}
                rows={3}
                maxLength={5000}
                value={p.description}
                onChange={(ev) =>
                  edit((d) => {
                    d.projects[i]!.description = ev.target.value;
                  })
                }
              />
            </F>
            <F label="Technologies used" htmlFor={`pj-te-${i}`}>
              <TagInput
                id={`pj-te-${i}`}
                value={p.technologies}
                onChange={(v) =>
                  edit((d) => {
                    d.projects[i]!.technologies = v;
                  })
                }
                placeholder="e.g. Python, MySQL"
              />
            </F>
            <div className="grid gap-3 sm:grid-cols-2">
              <F label="Project URL" htmlFor={`pj-u-${i}`}>
                <Input
                  id={`pj-u-${i}`}
                  inputMode="url"
                  placeholder="https://…"
                  maxLength={2048}
                  value={p.url}
                  onChange={(ev) =>
                    edit((d) => {
                      d.projects[i]!.url = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="GitHub URL" htmlFor={`pj-g-${i}`}>
                <Input
                  id={`pj-g-${i}`}
                  inputMode="url"
                  placeholder="https://github.com/…"
                  maxLength={2048}
                  value={p.github}
                  onChange={(ev) =>
                    edit((d) => {
                      d.projects[i]!.github = ev.target.value;
                    })
                  }
                />
              </F>
            </div>
          </Entry>
        ))}
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() =>
            edit((d) => {
              d.projects.push(emptyProject());
            })
          }
        >
          <Plus /> Add project
        </Button>
      </Section>

      <Section value="certs" title="Certifications" optional done={present.certifications}>
        <p className="text-xs text-muted-foreground">
          Certificates you tick under My Documents are added to the preview and PDF automatically.
        </p>
        {c.certifications.map((x, i) => (
          <Entry
            key={i}
            title={`Certification ${i + 1}`}
            onRemove={() =>
              edit((d) => {
                d.certifications.splice(i, 1);
              })
            }
          >
            <div className="grid gap-3 sm:grid-cols-2">
              <F label="Certification name" htmlFor={`ce-n-${i}`}>
                <Input
                  id={`ce-n-${i}`}
                  maxLength={200}
                  value={x.name}
                  onChange={(ev) =>
                    edit((d) => {
                      d.certifications[i]!.name = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Issuing organization" htmlFor={`ce-o-${i}`}>
                <Input
                  id={`ce-o-${i}`}
                  maxLength={200}
                  value={x.issuer}
                  onChange={(ev) =>
                    edit((d) => {
                      d.certifications[i]!.issuer = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Issue date" htmlFor={`ce-d-${i}`}>
                <Input
                  id={`ce-d-${i}`}
                  maxLength={20}
                  placeholder="2024 or Mar 2024"
                  value={x.issue_date}
                  onChange={(ev) =>
                    edit((d) => {
                      d.certifications[i]!.issue_date = ev.target.value;
                    })
                  }
                />
              </F>
              <F label="Credential URL" htmlFor={`ce-u-${i}`}>
                <Input
                  id={`ce-u-${i}`}
                  inputMode="url"
                  placeholder="https://…"
                  maxLength={2048}
                  value={x.url}
                  onChange={(ev) =>
                    edit((d) => {
                      d.certifications[i]!.url = ev.target.value;
                    })
                  }
                />
              </F>
            </div>
          </Entry>
        ))}
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() =>
            edit((d) => {
              d.certifications.push(emptyCertification());
            })
          }
        >
          <Plus /> Add certification
        </Button>
      </Section>

      <Section
        value="additional"
        title="Achievements & additional information"
        optional
        done={present.additional}
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <F label="Achievements" hint="One per line." className="sm:col-span-2">
            <LinesInput
              value={c.additional.achievements}
              onChange={(v) =>
                edit((d) => {
                  d.additional.achievements = v;
                })
              }
            />
          </F>
          <F label="Awards" hint="One per line.">
            <LinesInput
              value={c.additional.awards}
              onChange={(v) =>
                edit((d) => {
                  d.additional.awards = v;
                })
              }
            />
          </F>
          <F label="Workshops" hint="One per line.">
            <LinesInput
              value={c.additional.workshops}
              onChange={(v) =>
                edit((d) => {
                  d.additional.workshops = v;
                })
              }
            />
          </F>
          <F label="Internships" hint="One per line.">
            <LinesInput
              value={c.additional.internships}
              onChange={(v) =>
                edit((d) => {
                  d.additional.internships = v;
                })
              }
            />
          </F>
          <F label="Extracurricular activities" hint="One per line.">
            <LinesInput
              value={c.additional.extracurricular}
              onChange={(v) =>
                edit((d) => {
                  d.additional.extracurricular = v;
                })
              }
            />
          </F>
          <F label="Languages known" htmlFor="ad-lang" className="sm:col-span-2">
            <TagInput
              id="ad-lang"
              value={c.additional.languages_known}
              onChange={(v) =>
                edit((d) => {
                  d.additional.languages_known = v;
                })
              }
              placeholder="e.g. English"
            />
          </F>
        </div>
      </Section>
    </Accordion>
  );
}
