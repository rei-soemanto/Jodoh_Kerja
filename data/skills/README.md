# Skill knowledge graph

`skills.json` lists the IT skills Jodoh Kerja reasons about. Every skill ID used anywhere in the app comes from this file.

## Fields

| Field | Meaning |
|---|---|
| `id` | Lowercase kebab-case ID |
| `name` | The usual way of writing the skill |
| `aliases` | Other English and Indonesian ways of writing it. A name or alias belongs to one skill only |
| `hours` | The stated length of a public course for the skill, rounded to the nearest hour |
| `hoursSource` | The link to that course |
| `implies` | Knowing this skill means knowing those skills too (R1). Django implies Python |
| `equivalent` | Having this skill covers a requirement for those skills (R2), in this direction only. PostgreSQL covers SQL |
| `prereq` | Skills to learn before this one. The learning suggestions put them first. They never form a cycle |

`services/api/tests/knowledge/test_graph.py` checks the fields, that every link points to a known skill, that no name or alias belongs to two skills and that `prereq` has no cycle.

## How the skills were chosen

The skills come from the 801 requirement lines in Handayani (2026), *Job Skill Requirements from IT Job Advertisements, Indonesian IT Sector (2025)*, Mendeley Data V2, [doi:10.17632/zzy8v7ggkz.2](https://doi.org/10.17632/zzy8v7ggkz.2), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The dataset itself is not copied into this repository.

1. Each line was searched for named technologies, and the lines naming each one were counted (the "Lines" column below).
2. A technology named in at least two lines became a skill, if a public course with a stated length exists for it.
3. Several narrow terms were folded into one broader skill: LAN, WAN, Wi-Fi, IP addressing, DNS and DHCP into Computer Networking; hardware installation, printers and troubleshooting into IT Support; GitHub, GitLab and SourceTree into Git.
4. Microsoft Excel, Tableau and pandas are in the proposal's examples, so they are included although the dataset names them once or not at all. Dart is included because Flutter needs it first.
5. Web development was added after testing with CVs and job posts that ask for it as a field rather than a named technology. React, Vue.js, Next.js, Node.js, Laravel, Django and Spring Boot imply it, so a CV with any of them covers it through R1.

Named in at least two lines but left out, because no public course with a stated length was found: Windows Server (7 lines name Windows), MikroTik (4), Firebase (3), SQLite (3), Apache (3), CCTV (3), Symfony (2), WordPress (2), Redis (2) and Odoo (2). Named in one line only: CodeIgniter, Flask, Nginx, GraphQL, Google Cloud and .NET. A requirement for any of them is shown as unknown, never as missing.

## How the hours were chosen

Each skill takes the length its course states, in this order of preference:

1. A Dicoding class on that skill. The length is the "Total jam belajar" on the class page, also given as `courseWorkload` in the page data.
2. Otherwise a Codecademy or Coursera course on that skill alone. The length is the `courseWorkload` the course page publishes (schema.org), rounded to the nearest hour.

A course's length is the provider's estimate for a learner new to the topic, not a measurement. The lengths were read in December 2026 and can change when a provider updates a course.

| ID | Skill | Lines | Course | Hours |
|---|---|---|---|---|
| `python` | Python | 6 | [Memulai Pemrograman dengan Python (Dicoding)](https://www.dicoding.com/academies/86-memulai-pemrograman-dengan-python) | 60 |
| `java` | Java | 9 | [Memulai Pemrograman dengan Java (Dicoding)](https://www.dicoding.com/academies/60-memulai-pemrograman-dengan-java) | 15 |
| `kotlin` | Kotlin | 2 | [Memulai Pemrograman dengan Kotlin (Dicoding)](https://www.dicoding.com/academies/80-memulai-pemrograman-dengan-kotlin) | 50 |
| `javascript` | JavaScript | 7 | [Belajar Dasar Pemrograman JavaScript (Dicoding)](https://www.dicoding.com/academies/256-belajar-dasar-pemrograman-javascript) | 46 |
| `typescript` | TypeScript | 3 | [Learn TypeScript (Codecademy)](https://www.codecademy.com/learn/learn-typescript) | 10 |
| `php` | PHP | 10 | [Learn PHP (Codecademy)](https://www.codecademy.com/learn/learn-php) | 17 |
| `golang` | Go | 3 | [Learn Go (Codecademy)](https://www.codecademy.com/learn/learn-go) | 6 |
| `dart` | Dart | 0 | [Memulai Pemrograman dengan Dart (Dicoding)](https://www.dicoding.com/academies/191-memulai-pemrograman-dengan-dart) | 30 |
| `html` | HTML | 5 | [Learn HTML (Codecademy)](https://www.codecademy.com/learn/learn-html) | 7 |
| `css` | CSS | 4 | [Learn CSS (Codecademy)](https://www.codecademy.com/learn/learn-css) | 6 |
| `web-development` | Web development | not counted | [Belajar Dasar Pemrograman Web (Dicoding)](https://www.dicoding.com/academies/123-belajar-dasar-pemrograman-web) | 45 |
| `react` | React | 8 | [Belajar Membuat Aplikasi Web dengan React (Dicoding)](https://www.dicoding.com/academies/403-belajar-membuat-aplikasi-web-dengan-react) | 35 |
| `vue` | Vue.js | 6 | [Learn Vue.js (Codecademy)](https://www.codecademy.com/learn/learn-vue-js) | 4 |
| `nextjs` | Next.js | 3 | [Learn Next.js (Codecademy)](https://www.codecademy.com/learn/learn-next-js) | 12 |
| `nodejs` | Node.js | 3 | [Learn Node.js (Codecademy)](https://www.codecademy.com/learn/learn-node-js) | 5 |
| `react-native` | React Native | 2 | [Learn React Native (Codecademy)](https://www.codecademy.com/learn/learn-react-native) | 13 |
| `laravel` | Laravel | 9 | [Master Full-Stack Web Development with Laravel & PHP (Coursera)](https://www.coursera.org/learn/laravel-framework-and-php) | 13 |
| `django` | Django | 3 | [Web Application Technologies and Django (Coursera)](https://www.coursera.org/learn/django-database-web-apps) | 12 |
| `spring-boot` | Spring Boot | 3 | [Java Spring Boot (Coursera)](https://www.coursera.org/learn/java-spring-boot) | 15 |
| `flutter` | Flutter | 2 | [Belajar Membuat Aplikasi Flutter untuk Pemula (Dicoding)](https://www.dicoding.com/academies/159-belajar-membuat-aplikasi-flutter-untuk-pemula) | 40 |
| `android` | Android Development | 6 | [Belajar Membuat Aplikasi Android untuk Pemula (Dicoding)](https://www.dicoding.com/academies/51-belajar-membuat-aplikasi-android-untuk-pemula) | 60 |
| `rest-api` | REST API | 40 | [APIs (Coursera)](https://www.coursera.org/learn/apis) | 20 |
| `sql` | SQL | 6 | [Belajar Dasar Structured Query Language (SQL) (Dicoding)](https://www.dicoding.com/academies/600-belajar-dasar-structured-query-language-sql) | 11 |
| `mysql` | MySQL | 10 | [Database Structures and Management with MySQL (Coursera)](https://www.coursera.org/learn/database-structures-and-management-with-mysql) | 32 |
| `postgresql` | PostgreSQL | 6 | [Database Design and Basic SQL in PostgreSQL (Coursera)](https://www.coursera.org/learn/database-design-postgresql) | 14 |
| `oracle-database` | Oracle Database | 3 | [Oracle SQL Basics (Coursera)](https://www.coursera.org/learn/oracle-sql-basics) | 9 |
| `mongodb` | MongoDB | 2 | [Learn MongoDB (Codecademy)](https://www.codecademy.com/learn/learn-mongodb) | 5 |
| `excel` | Microsoft Excel | 1 | [Excel Skills for Business: Essentials (Coursera)](https://www.coursera.org/learn/excel-essentials) | 26 |
| `tableau` | Tableau | 1 | [Fundamentals of Visualization with Tableau (Coursera)](https://www.coursera.org/learn/data-visualization-tableau) | 7 |
| `pandas` | pandas | 0 | [Learn Data Analysis with Pandas (Codecademy)](https://www.codecademy.com/learn/data-processing-pandas) | 6 |
| `machine-learning` | Machine Learning | 2 | [Belajar Machine Learning untuk Pemula (Dicoding)](https://www.dicoding.com/academies/184-belajar-machine-learning-untuk-pemula) | 90 |
| `git` | Git | 10 | [Belajar Dasar Git untuk Developer (Dicoding)](https://www.dicoding.com/academies/630-belajar-dasar-git-untuk-developer) | 16 |
| `docker` | Docker | 5 | [Docker for Beginners with Hands-on labs (Coursera)](https://www.coursera.org/learn/docker-for-the-absolute-beginner) | 10 |
| `ci-cd` | CI/CD | 6 | [Belajar Implementasi CI/CD (Dicoding)](https://www.dicoding.com/academies/428-belajar-implementasi-ci-cd) | 30 |
| `aws` | Amazon Web Services | 4 | [AWS Cloud Practitioner: Learn Core AWS Cloud Concepts (Coursera)](https://www.coursera.org/learn/aws-cloud-practitioner-essentials) | 36 |
| `linux` | Linux | 5 | [Menjadi Linux System Administrator (Dicoding)](https://www.dicoding.com/academies/423-menjadi-linux-system-administrator) | 25 |
| `computer-networking` | Computer Networking | 63 | [Belajar Jaringan Komputer untuk Pemula (Dicoding)](https://www.dicoding.com/academies/387-belajar-jaringan-komputer-untuk-pemula) | 25 |
| `cisco-networking` | Cisco Networking | 4 | [Basics of Cisco Networking (Coursera)](https://www.coursera.org/learn/basics-of-cisco-networking) | 12 |
| `cybersecurity` | Cyber Security | 30 | [Belajar Dasar Cyber Security (Dicoding)](https://www.dicoding.com/academies/893-belajar-dasar-cyber-security) | 20 |
| `it-support` | IT Support | 63 | [Technical Support Fundamentals (Coursera)](https://www.coursera.org/learn/technical-support-fundamentals) | 19 |
| `ui-ux-design` | UI/UX Design | 11 | [Belajar Dasar UX Design (Dicoding)](https://www.dicoding.com/academies/335-belajar-dasar-ux-design) | 36 |
| `seo` | SEO | 6 | [Introduction to Google SEO (Coursera)](https://www.coursera.org/learn/search-engine-optimization) | 14 |
| `software-testing` | Software Testing | 21 | [Introduction to Software Testing (Coursera)](https://www.coursera.org/learn/introduction-software-testing) | 30 |
| `agile` | Agile | 3 | [Agile Project Management (Coursera)](https://www.coursera.org/learn/agile-project-management) | 20 |

## Soft skills

`soft-skills.json` lists the soft skills Jodoh Kerja recognises: teamwork, willingness to learn, communication, problem solving, adaptability, time management, leadership, attention to detail and critical thinking. Each has an ID, a name and English and Indonesian aliases ("collaborative", "kerja sama tim", "mau belajar"). They are not part of the graph: they have no study hours, no links and never appear in the learning suggestions. A soft skill the job asks for is covered when the CV names it, or by rule R8 when the CV has at least one job, internship or project entry. Their names and aliases must not repeat a name or alias in `skills.json`; building the lexicon fails if they do.
