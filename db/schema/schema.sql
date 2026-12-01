--
-- PostgreSQL database dump
--


-- Dumped from database version 16.16
-- Dumped by pg_dump version 16.16

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: databasechangelog; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.databasechangelog (
    id character varying(255) NOT NULL,
    author character varying(255) NOT NULL,
    filename character varying(255) NOT NULL,
    dateexecuted timestamp without time zone NOT NULL,
    orderexecuted integer NOT NULL,
    exectype character varying(10) NOT NULL,
    md5sum character varying(35),
    description character varying(255),
    comments character varying(255),
    tag character varying(255),
    liquibase character varying(20),
    contexts character varying(255),
    labels character varying(255),
    deployment_id character varying(10)
);


--
-- Name: databasechangeloglock; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.databasechangeloglock (
    id integer NOT NULL,
    locked boolean NOT NULL,
    lockgranted timestamp without time zone,
    lockedby character varying(255)
);


--
-- Name: decision; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.decision (
    incident_id integer NOT NULL,
    kind text NOT NULL,
    decision_date date NOT NULL,
    case_number text,
    authority text,
    CONSTRAINT decision_authority_check CHECK ((char_length(authority) <= 200)),
    CONSTRAINT decision_case_number_check CHECK ((case_number ~ '^[0-9]+$'::text)),
    CONSTRAINT decision_case_number_check1 CHECK ((char_length(case_number) <= 50)),
    CONSTRAINT decision_check CHECK (((kind = 'возбуждено уголовное дело'::text) = (case_number IS NOT NULL))),
    CONSTRAINT decision_check1 CHECK (((kind = 'передано по территориальному признаку'::text) = (authority IS NOT NULL))),
    CONSTRAINT decision_decision_date_check CHECK ((decision_date <= CURRENT_DATE)),
    CONSTRAINT decision_kind_check CHECK ((kind = ANY (ARRAY['отказано в возбуждении дела'::text, 'возбуждено уголовное дело'::text, 'передано по территориальному признаку'::text])))
);


--
-- Name: incident; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.incident (
    id integer NOT NULL,
    reg_number text NOT NULL,
    reg_date date NOT NULL,
    type text NOT NULL,
    summary text NOT NULL,
    CONSTRAINT incident_reg_date_check CHECK ((reg_date <= CURRENT_DATE)),
    CONSTRAINT incident_summary_check CHECK (((btrim(summary) <> ''::text) AND (char_length(summary) <= 1000)))
);


--
-- Name: incident_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.incident ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.incident_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: incident_number_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.incident_number_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: incident_type; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.incident_type (
    name text NOT NULL
);


--
-- Name: participation; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.participation (
    incident_id integer NOT NULL,
    person_id integer NOT NULL,
    role text NOT NULL
);


--
-- Name: person; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.person (
    id integer NOT NULL,
    reg_number text NOT NULL,
    last_name text NOT NULL,
    first_name text NOT NULL,
    middle_name text,
    address text NOT NULL,
    convictions integer DEFAULT 0 NOT NULL,
    CONSTRAINT person_convictions_check CHECK ((convictions >= 0))
);


--
-- Name: person_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.person ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.person_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: person_number_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.person_number_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: person_role; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.person_role (
    name text NOT NULL
);


--
-- Name: databasechangeloglock databasechangeloglock_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.databasechangeloglock
    ADD CONSTRAINT databasechangeloglock_pkey PRIMARY KEY (id);


--
-- Name: decision decision_case_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.decision
    ADD CONSTRAINT decision_case_number_key UNIQUE (case_number);


--
-- Name: decision decision_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.decision
    ADD CONSTRAINT decision_pkey PRIMARY KEY (incident_id);


--
-- Name: incident incident_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.incident
    ADD CONSTRAINT incident_pkey PRIMARY KEY (id);


--
-- Name: incident incident_reg_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.incident
    ADD CONSTRAINT incident_reg_number_key UNIQUE (reg_number);


--
-- Name: incident_type incident_type_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.incident_type
    ADD CONSTRAINT incident_type_pkey PRIMARY KEY (name);


--
-- Name: participation participation_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.participation
    ADD CONSTRAINT participation_pkey PRIMARY KEY (incident_id, person_id, role);


--
-- Name: person person_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.person
    ADD CONSTRAINT person_pkey PRIMARY KEY (id);


--
-- Name: person person_reg_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.person
    ADD CONSTRAINT person_reg_number_key UNIQUE (reg_number);


--
-- Name: person_role person_role_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.person_role
    ADD CONSTRAINT person_role_pkey PRIMARY KEY (name);


--
-- Name: incident_reg_date_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX incident_reg_date_idx ON public.incident USING btree (reg_date);


--
-- Name: participation_person_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX participation_person_idx ON public.participation USING btree (person_id);


--
-- Name: decision decision_incident_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.decision
    ADD CONSTRAINT decision_incident_id_fkey FOREIGN KEY (incident_id) REFERENCES public.incident(id);


--
-- Name: incident incident_type_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.incident
    ADD CONSTRAINT incident_type_fkey FOREIGN KEY (type) REFERENCES public.incident_type(name);


--
-- Name: participation participation_incident_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.participation
    ADD CONSTRAINT participation_incident_id_fkey FOREIGN KEY (incident_id) REFERENCES public.incident(id);


--
-- Name: participation participation_person_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.participation
    ADD CONSTRAINT participation_person_id_fkey FOREIGN KEY (person_id) REFERENCES public.person(id);


--
-- Name: participation participation_role_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.participation
    ADD CONSTRAINT participation_role_fkey FOREIGN KEY (role) REFERENCES public.person_role(name);


--
-- PostgreSQL database dump complete
--


