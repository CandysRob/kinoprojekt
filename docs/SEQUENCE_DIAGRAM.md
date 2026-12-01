# Sequence diagram: opening a film page and loading its screenings

The diagram is written in [Mermaid](https://mermaid.js.org/syntax/sequenceDiagram.html), so GitHub draws it
directly on this page. To edit it, paste the code into <https://mermaid.live/> or into draw.io
(Arrange → Insert → Advanced → Mermaid).

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant F as Vue frontend<br/>(FilmDetailView)
    participant A as Django REST API
    participant C as Cache<br/>(Redis)
    participant D as PostgreSQL

    U->>F: Click a film card
    F->>F: Open /filmid/{id}, show "Laen…"

    Note over F,A: Promise.all sends both requests at the same time (asynchronous)
    par Film details
        F-)A: GET /api/movies/{id}/
        A->>D: SELECT movie + genres
        D-->>A: movie row (or no row)
        alt movie found
            A-->>F: 200 OK (movie JSON)
        else movie not found
            A-->>F: 404 Not Found
        end
    and Screenings of this film
        F-)A: GET /api/screenings/?movie={id}
        A->>C: get("api:screening:list:{id}:all")
        alt cache hit
            C-->>A: cached screening list
        else cache miss
            C-->>A: nothing
            A->>D: SELECT future screenings + hall + cinema
            D-->>A: screening rows
            A->>C: set(key, list, 60 s)
        end
        A-->>F: 200 OK (screenings JSON)
    end

    Note over F: Waits until both responses have arrived
    alt both requests succeeded
        alt film has screenings
            F-->>U: Film info + screenings table (date, time, cinema, hall, price)
        else no screenings
            F-->>U: Film info + "Sellel filmil pole praegu seansse."
        end
    else film not found (404)
        F-->>U: "Sellist filmi ei leitud." + "Proovi uuesti" button
    else no response / timeout (backend down, network error, 5xx)
        F-->>U: Error message + "Proovi uuesti" button
        opt User clicks "Proovi uuesti"
            U->>F: Retry (load() runs again from step 3)
        end
    end
```

### How to read the arrows

| Arrow | Meaning | Where in the diagram |
| --- | --- | --- |
| Solid line, filled arrowhead | **synchronous** call: the sender waits for the answer | Django → Redis, Django → PostgreSQL, user actions |
| Solid line, open arrowhead | **asynchronous** call: the sender does not stop and wait | Vue → Django API (`fetch`) |
| Dashed line | response (return message) | every answer coming back |

Blocks used: `par` (two requests running at the same time), `alt` (different outcomes: cache hit/miss,
found/not found, success/error/no response) and `opt` (optional retry).

## Lifelines

| Lifeline | What it is in our project |
| --- | --- |
| **User** | a visitor of the cinema website |
| **Vue frontend** | `frontend/src/views/FilmDetailView.vue` and `frontend/src/api.js`, running in the browser |
| **Django REST API** | `cinema/api_views.py` (`MovieViewSet`, `ScreeningViewSet`) |
| **Cache (Redis)** | Django cache, used by `CachedListMixin` for lists (the `redis` service in `docker-compose.yml`) |
| **PostgreSQL** | the database (`db` service), read through the Django ORM |

(In development the browser actually talks to Vite, which forwards `/api` to Django. The diagram leaves this
proxy out because it does not change the process.)

## Explanation

We chose **opening a film page** because it is the main process that already works in our app from start to
end. Buying a ticket would be the most obvious choice, but booking does not exist yet: the database has the
`broneeringud`, `broneeritud_kohad` and `maksed` tables, but there is no API or page for them. A diagram of a
process that does not exist would be guesswork. Every step in this diagram matches real code.

The process starts when the user clicks a film card. The Vue page opens and shows "Laen…". Then it sends two
requests **at the same time** with `Promise.all`: one for the film details and one for the film's future
screenings. These calls are asynchronous: the browser does not freeze while waiting, and the second request
does not wait for the first.

On the server, Django handles each request synchronously, step by step. For the film details it reads the
film and its genres from PostgreSQL. If the film does not exist, it answers `404`. For the screenings list it
first asks the cache. On a **cache hit** it returns the saved list right away. On a **cache miss** it reads the
future screenings (with hall and cinema) from PostgreSQL, saves the result in the cache for 60 seconds and
returns it. The cache is cleared automatically when screenings are changed (`cinema/signals.py`).

When both answers have arrived, the page shows the film info and a table of screenings, or the message that
the film has no screenings. If the film was not found, or the server did not answer (backend down, network
error, timeout), the user sees an error message and a **"Proovi uuesti"** button that runs the whole loading
again.

## Questions

### 1. When to use UML diagrams?

- **Before coding**, to plan how a feature should work and which parts of the system take part in it.
- **When explaining a system** to teammates, teachers, clients or new developers who have not seen the code.
- **When a process has many participants or branches** (user, frontend, backend, cache, database) and it is
  hard to keep it all in your head.
- **When documenting** an existing system, so that the knowledge does not live only in one person's head.
- **When looking for problems**, for example missing error handling, too many database calls or steps that
  could run at the same time.

### 2. What other types of UML diagrams are there and when to use them?

UML 2 has 14 diagram types in two groups.

**Structure diagrams** show what the system is made of:

| Diagram | When to use it |
| --- | --- |
| Class diagram | to show classes, their fields, methods and relationships. The most common one. For us: the models in `cinema/models.py` (Movie, Screening, Booking…). |
| Object diagram | to show example objects (instances) and their values at one moment, e.g. one screening with two booked seats. |
| Component diagram | to show the big parts of the system and how they connect, e.g. Vue frontend, Django API, database. |
| Composite structure diagram | to show the inside of one class or component and how its parts work together. |
| Deployment diagram | to show where the software runs: servers, containers, networks. For us: the Docker services `db`, `redis`, `backend`, `frontend`. |
| Package diagram | to show how code is grouped into packages/modules and which depends on which (e.g. `config`, `cinema`, `frontend`). |
| Profile diagram | to extend UML with your own stereotypes for a special field. Rarely used in normal projects. |

**Behaviour diagrams** show what the system does:

| Diagram | When to use it |
| --- | --- |
| Use case diagram | at the start of a project, to show who the users (actors) are and what they can do, e.g. "browse films", "book a ticket", "manage screenings" (admin). |
| Activity diagram | to show the steps and decisions of a process, similar to a flowchart. Our `FLOWCHART.md` is close to this. |
| State machine diagram | to show the states an object can be in and what moves it between them, e.g. a booking could go from `ootel` (the default status) to paid or cancelled. |
| Sequence diagram | to show messages between participants in time order (this document). |
| Communication diagram | like a sequence diagram, but focuses on which objects are connected instead of the exact timing. |
| Timing diagram | when exact time matters, e.g. how long a seat stays reserved before payment must be done. |
| Interaction overview diagram | to connect many sequence diagrams into one bigger flow (activity diagram where the steps are interactions). |

### 3. Asynchronous and synchronous: which are we using?

- **Synchronous:** the sender sends a message and **waits** until the answer comes back before doing
  anything else. Example: a phone call.
- **Asynchronous:** the sender sends a message and **continues working** without waiting. The answer is
  handled later when it arrives. Example: a text message.

**We use both:**

- **Frontend → API is asynchronous.** `api.js` uses `fetch` with `async`/`await`. The browser keeps working
  while the request is on the way, and the film page sends both requests at once with `Promise.all`, so the
  page loads faster than if it asked one after the other.
- **Inside the backend everything is synchronous.** Django (`runserver`, normal views and the ORM) handles a
  request step by step: it asks the cache, **waits**, then asks PostgreSQL, **waits**, then sends the answer.

### 4. What benefits do UML diagrams offer?

- **Shared understanding:** everyone in the team sees the same picture instead of everyone imagining it differently.
- **Finding problems early:** missing steps, error cases or slow parts are easier to spot on a diagram than in
  code. Drawing this one showed clearly that a missing film still triggers the screenings request.
- **Easier communication** with people who do not read code (teachers, clients, designers).
- **Documentation:** new team members understand the system faster.
- **Standard notation:** UML is a known standard, so anyone who knows UML can read the diagram without extra
  explanation.
- **Better planning:** the next features (seat selection, booking, payment) can be drawn before they are
  built, which makes the work easier to split between team members.
