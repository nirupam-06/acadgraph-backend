from flask import Flask, jsonify, request
from flask_cors import CORS
from neo4j import GraphDatabase
import os

app = Flask(__name__)
CORS(app)

NEO4J_URI = os.getenv("NEO4J_URI", "neo4j+s://a78c79ba.databases.neo4j.io")
NEO4J_USER = os.getenv("NEO4J_USER", "a78c79ba")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "NQkbT2SIkZmiEJmeljNaKTxkbu9VfbTkDL77FycXjIE")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def get_session():
    return driver.session()

@app.route("/api/seed", methods=["POST"])
def seed():
    with get_session() as s:
        s.run("MATCH (n) DETACH DELETE n")
        s.run("""
        CREATE
          (t1:Teacher {id:'T1', name:'Dr. Ramesh Kumar', dept:'CSE', email:'ramesh@vitap.ac.in'}),
          (t2:Teacher {id:'T2', name:'Prof. Anita Sharma', dept:'ECE', email:'anita@vitap.ac.in'}),
          (t3:Teacher {id:'T3', name:'Dr. Suresh Patel', dept:'MATHS', email:'suresh@vitap.ac.in'}),
          (c1:Course {id:'CS101', name:'Data Structures', credits:4, dept:'CSE'}),
          (c2:Course {id:'CS201', name:'Database Systems', credits:4, dept:'CSE'}),
          (c3:Course {id:'CS301', name:'Machine Learning', credits:3, dept:'CSE'}),
          (c4:Course {id:'EC101', name:'Digital Circuits', credits:3, dept:'ECE'}),
          (c5:Course {id:'MA101', name:'Linear Algebra', credits:4, dept:'MATHS'}),
          (s1:Student {id:'S1', name:'Nirupam Kakani', roll:'21CSE001', cgpa:7.9, year:2}),
          (s2:Student {id:'S2', name:'Priya Reddy', roll:'21CSE002', cgpa:8.5, year:2}),
          (s3:Student {id:'S3', name:'Arjun Mehta', roll:'21CSE003', cgpa:7.2, year:2}),
          (s4:Student {id:'S4', name:'Sneha Das', roll:'21ECE001', cgpa:9.1, year:3}),
          (s5:Student {id:'S5', name:'Rahul Verma', roll:'21CSE004', cgpa:6.8, year:1}),
          (t1)-[:TEACHES]->(c1),(t1)-[:TEACHES]->(c2),(t1)-[:TEACHES]->(c3),
          (t2)-[:TEACHES]->(c4),(t3)-[:TEACHES]->(c5),
          (s1)-[:ENROLLED_IN {grade:'A', semester:3}]->(c1),
          (s1)-[:ENROLLED_IN {grade:'B+', semester:4}]->(c2),
          (s1)-[:ENROLLED_IN {grade:'A+', semester:5}]->(c3),
          (s2)-[:ENROLLED_IN {grade:'A+', semester:3}]->(c1),
          (s2)-[:ENROLLED_IN {grade:'A', semester:4}]->(c2),
          (s3)-[:ENROLLED_IN {grade:'B', semester:3}]->(c1),
          (s3)-[:ENROLLED_IN {grade:'A', semester:5}]->(c3),
          (s4)-[:ENROLLED_IN {grade:'A+', semester:3}]->(c4),
          (s4)-[:ENROLLED_IN {grade:'A', semester:3}]->(c5),
          (s5)-[:ENROLLED_IN {grade:'C+', semester:1}]->(c1),
          (s5)-[:ENROLLED_IN {grade:'B', semester:1}]->(c5),
          (s1)-[:FRIENDS_WITH]->(s2),(s2)-[:FRIENDS_WITH]->(s3),
          (s1)-[:FRIENDS_WITH]->(s3),(s4)-[:FRIENDS_WITH]->(s2)
        """)
    return jsonify({"message": "Database seeded successfully!"})

@app.route("/api/stats")
def stats():
    with get_session() as s:
        r = s.run("""
            MATCH (st:Student) WITH count(st) AS students
            MATCH (c:Course)   WITH students, count(c) AS courses
            MATCH (t:Teacher)  WITH students, courses, count(t) AS teachers
            MATCH ()-[e:ENROLLED_IN]->() WITH students, courses, teachers, count(e) AS enrollments
            RETURN students, courses, teachers, enrollments
        """).single()
        return jsonify(dict(r))

@app.route("/api/topper")
def topper():
    with get_session() as s:
        res = s.run("MATCH (s:Student) RETURN s.name AS name, s.cgpa AS cgpa ORDER BY cgpa DESC LIMIT 5")
        return jsonify([dict(r) for r in res])

@app.route("/api/students")
def get_students():
    with get_session() as s:
        res = s.run("MATCH (s:Student) RETURN s ORDER BY s.name")
        return jsonify([dict(r["s"]) for r in res])

@app.route("/api/students", methods=["POST"])
def add_student():
    d = request.json
    with get_session() as s:
        s.run("CREATE (s:Student {id:$id,name:$name,roll:$roll,cgpa:$cgpa,year:$year})",
              id=d["id"], name=d["name"], roll=d["roll"], cgpa=float(d["cgpa"]), year=int(d["year"]))
    return jsonify({"message": "Student added!"})

@app.route("/api/students/<sid>", methods=["DELETE"])
def delete_student(sid):
    with get_session() as s:
        s.run("MATCH (s:Student {id:$id}) DETACH DELETE s", id=sid)
    return jsonify({"message": "Student deleted!"})

@app.route("/api/courses")
def get_courses():
    with get_session() as s:
        res = s.run("""
            MATCH (c:Course)
            OPTIONAL MATCH (t:Teacher)-[:TEACHES]->(c)
            OPTIONAL MATCH (s:Student)-[:ENROLLED_IN]->(c)
            RETURN c, t.name AS teacher, count(DISTINCT s) AS enrolled
        """)
        out = []
        for r in res:
            row = dict(r["c"]); row["teacher"] = r["teacher"]; row["enrolled"] = r["enrolled"]
            out.append(row)
        return jsonify(out)

@app.route("/api/courses", methods=["POST"])
def add_course():
    d = request.json
    with get_session() as s:
        s.run("CREATE (c:Course {id:$id,name:$name,credits:$credits,dept:$dept})",
              id=d["id"], name=d["name"], credits=int(d["credits"]), dept=d["dept"])
        if d.get("teacherId"):
            s.run("MATCH (t:Teacher {id:$tid}),(c:Course {id:$cid}) CREATE (t)-[:TEACHES]->(c)",
                  tid=d["teacherId"], cid=d["id"])
    return jsonify({"message": "Course added!"})

@app.route("/api/teachers")
def get_teachers():
    with get_session() as s:
        res = s.run("MATCH (t:Teacher) OPTIONAL MATCH (t)-[:TEACHES]->(c:Course) RETURN t, collect(c.name) AS courses")
        out = []
        for r in res:
            row = dict(r["t"]); row["courses"] = r["courses"]; out.append(row)
        return jsonify(out)

@app.route("/api/enroll", methods=["POST"])
def enroll():
    d = request.json
    with get_session() as s:
        s.run("""
            MATCH (s:Student {id:$sid}),(c:Course {id:$cid})
            MERGE (s)-[e:ENROLLED_IN]->(c)
            SET e.grade=$grade, e.semester=$semester
        """, sid=d["studentId"], cid=d["courseId"], grade=d.get("grade","N/A"), semester=int(d.get("semester",1)))
    return jsonify({"message": "Enrolled!"})

@app.route("/api/graph")
def graph():
    with get_session() as s:
        nodes = {}; edges = []
        res = s.run("""
            MATCH (a)-[r]->(b)
            WHERE (a:Student OR a:Teacher OR a:Course) AND (b:Student OR b:Teacher OR b:Course)
            RETURN a, b, type(r) AS rel, r
        """)
        for rec in res:
            for node, label in [(rec["a"], list(rec["a"].labels)[0]),(rec["b"], list(rec["b"].labels)[0])]:
                nid = node["id"]
                if nid not in nodes:
                    nodes[nid] = {"id": nid, "label": node.get("name","?"), "type": label}
            edges.append({"from": rec["a"]["id"], "to": rec["b"]["id"], "rel": rec["rel"]})
        return jsonify({"nodes": list(nodes.values()), "edges": edges})

@app.route("/api/students/<sid>/courses")
def student_courses(sid):
    with get_session() as s:
        res = s.run("""
            MATCH (s:Student {id:$id})-[e:ENROLLED_IN]->(c:Course)
            OPTIONAL MATCH (t:Teacher)-[:TEACHES]->(c)
            RETURN c, e.grade AS grade, e.semester AS semester, t.name AS teacher
        """, id=sid)
        out = []
        for r in res:
            row = dict(r["c"]); row["grade"]=r["grade"]; row["semester"]=r["semester"]; row["teacher"]=r["teacher"]
            out.append(row)
        return jsonify(out)

@app.route("/api/search")
def search():
    q = request.args.get("q","").strip()
    if not q: return jsonify([])
    with get_session() as s:
        res = s.run("""
            MATCH (n) WHERE (n:Student OR n:Course OR n:Teacher) AND toLower(n.name) CONTAINS toLower($q)
            RETURN n, labels(n)[0] AS type LIMIT 10
        """, q=q)
        return jsonify([{"data": dict(r["n"]), "type": r["type"]} for r in res])

@app.route("/api/recommend/<name>")
def recommend(name):
    with get_session() as s:
        res = s.run("""
            MATCH (s:Student {name:$name})-[:ENROLLED_IN]->(c1)<-[:ENROLLED_IN]-(other)-[:ENROLLED_IN]->(c2)
            WHERE NOT (s)-[:ENROLLED_IN]->(c2)
            RETURN DISTINCT c2.name AS course LIMIT 5
        """, name=name)
        return jsonify([r["course"] for r in res])

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
